using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Puppeteers
{
    /// <summary>
    /// «Погода» локаций Акта III без единого нового PNG/аудио. Создаётся один раз
    /// из <see cref="LevelBuilder.Build"/> под корнем уровня и живёт до перезагрузки.
    ///
    /// Эффекты сделаны camera-space спрайтами, а не Overlay-канвасом: `ShotRunner.Capture`
    /// рендерит камеру в RenderTexture, и Overlay-канвасы в такие кадры не попадают.
    /// Поэтому тинт/виньетка/снег видны и в игре, и на скриншотах.
    ///
    /// * цветовой тинт (аддитивный, из `fx/glow`/`Solid` и процедурной виньетки) —
    ///   холодный у дворца, тёплый сумрак у коридора, золото у кабинета;
    /// * процедурные частицы из существующего спрайта `fx/glow`: снег/иней (ice),
    ///   пыль (corridor), угли/искры (cabinet);
    /// * мир-пространственные свечения Light2D + аддитивные glow-пятна (`fx/glow`);
    /// * декор из существующих спрайтов: ледяные кристаллы и сталактиты (`env/spikes`),
    ///   висящие куклы (`props/prop_puppet_hanging`), шестерни (`props/prop_gear`),
    ///   ковровая дорожка и канделябры (`env/curtain`/`env/chandelier`).
    ///
    /// Геометрия и коллайдеры не меняются — только визуал, поэтому baked-префабы и BFS
    /// остаются валидными.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public class LevelAmbience : MonoBehaviour
    {
        // --- Camera-space слой (спрайты рисуются поверх мира, но внутри рендера камеры) ---
        const int TintOrder = 31000;
        const int VignetteOrder = 31200;
        const int ParticleOrder = 31400;
        const float LayerDistance = 0f;
        const int VignetteSize = 96;

        // --- Финал: «Кукловод · Истинная форма» в Кабинете ---
        // -25: выше всего старого декора (самый высокий — LevelBack+2 = -98), но ниже тайлов (-20)
        // и персонажей — затемняется фон/декор, а пол, герой и босс остаются читаемыми.
        const int DirectorShadeOrder = Sorting.Level - 25;
        const int DirectorMistOrder = TintOrder - 100; // 30900: лёгкая холодная дымка над миром
        const float DirectorShadeAlpha = 0.74f;
        // W5: если есть отдельная живописная арена (bg_director_arena), вуаль только для глубины —
        // арену должно быть видно (было 0.74 для старого bg_cabinet).
        const float DirectorShadeAlphaWithArena = 0.34f;
        const float DirectorMistAlpha = 0.20f;
        const float DirectorFadeInTime = 1.2f;
        const float DirectorFadeOutTime = 1.8f;

        struct Particle
        {
            public SpriteRenderer Renderer;
            public float X;
            public float Y;
            public float Speed;
            public float Sway;
            public float Phase;
            public float Size;
            public float BaseAlpha;
            public int Mode;            // 0 — снег вниз, 1 — пыль, 2 — угли вверх
            public Color Color;
        }

        struct FlickerLight
        {
            public Light2D Light;
            public float Base;
            public float Phase;
            public float Speed;
        }

        struct SwayTransform
        {
            public Transform Transform;
            public float Phase;
            public float Amount;
            public float BaseZ;
        }

        readonly List<SwayTransform> sway = new List<SwayTransform>();
        readonly List<FlickerLight> flicker = new List<FlickerLight>();
        Particle[] particles = new Particle[0];

        Transform screenRoot;
        SpriteRenderer tint;
        SpriteRenderer vignette;
        Camera cam;
        float halfWidth = 17f;
        float halfHeight = 7.4f;
        Color tintColor;
        Color vignetteColor;
        string levelId = "";
        float time;
        System.Random rng = new System.Random(1337);

        // Финальный босс (Кабинет): затемнение фона + синее пламя и золото у босса.
        SpriteRenderer directorShade;
        SpriteRenderer directorMist;
        SpriteRenderer[] directorFlames = new SpriteRenderer[0];
        SpriteRenderer[] directorFlameCores = new SpriteRenderer[0];
        SpriteRenderer directorBlueBed;
        SpriteRenderer directorGoldHalo;
        Light2D directorBlueLight;
        Light2D directorGoldLight;
        Vector2 directorFallbackPos;
        Vector2 directorLastPos;
        float directorWeight;
        bool directorArenaPresent;
        bool directorGoldArena;
        static Material unlitScreenMaterial;

        static readonly Color DirectorTintColor = new Color(0.16f, 0.32f, 0.85f, 0.10f);
        static readonly Color DirectorVignetteColor = new Color(0.012f, 0.018f, 0.045f, 0.60f);
        static readonly Color DirectorFlameOuterColor = new Color(0.14f, 0.34f, 1f, 1f);
        static readonly Color DirectorFlameCoreColor = new Color(0.62f, 0.84f, 1f, 1f);
        static readonly Color DirectorGoldColor = new Color(1f, 0.78f, 0.42f, 1f);
        static readonly Color DirectorEmberColor = new Color(0.55f, 0.78f, 1f, 1f);
        // Phase 5 / P0: финальная арена — абсолютный чёрный + золотой контровой свет на всю ширину.
        static readonly Color DirectorArenaShadeColor = new Color(0.004f, 0.003f, 0.002f, 1f);
        static readonly Color DirectorArenaMistColor = new Color(0.05f, 0.032f, 0.014f, 1f);
        static readonly Color DirectorArenaTintColor = new Color(0.58f, 0.36f, 0.12f, 0.055f);
        static readonly Color DirectorArenaVignetteColor = new Color(0.012f, 0.007f, 0.003f, 0.64f);
        static readonly Color DirectorArenaFlameOuterColor = new Color(1f, 0.62f, 0.22f, 1f);
        static readonly Color DirectorArenaFlameCoreColor = new Color(1f, 0.94f, 0.72f, 1f);
        static readonly Color DirectorArenaEmberColor = new Color(1f, 0.70f, 0.30f, 1f);

        /// <summary>Текущий LevelAmbience уровня (для ParallaxBackdrop: вес кроссфейда арены).</summary>
        public static LevelAmbience Active { get; private set; }

        /// <summary>0..1: насколько включено финальное затемнение Кабинета (для проверок/скриншотов).</summary>
        public float DirectorWeight { get { return directorWeight; } }

        /// <summary>Идёт ли сейчас бой с Истинным Кукловодом в Кабинете.</summary>
        public bool DirectorFightActive
        {
            get { return levelId == "cabinet" && BossPuppet.Active != null && BossPuppet.Active.BossId == "boss.director"; }
        }

        public static bool IsAct3Level(string id)
        {
            return id == "ice" || id == "corridor" || id == "cabinet";
        }

        /// <summary>Создаёт ambience для ice/corridor/cabinet; для остальных локаций вернёт null.</summary>
        public static LevelAmbience Create(LevelRuntime rt, GameContext ctx)
        {
            if (rt == null || rt.Def == null || !IsAct3Level(rt.Def.Id))
            {
                return null;
            }

            var go = new GameObject("LevelAmbience");
            go.transform.SetParent(rt.Root, false);
            var ambience = go.AddComponent<LevelAmbience>();
            Active = ambience;
            ambience.Build(rt, ctx);
            return ambience;
        }

        void OnDestroy()
        {
            if (Active == this)
            {
                Active = null;
            }
        }

        // ------------------------------------------------------------------ setup

        void Build(LevelRuntime rt, GameContext ctx)
        {
            levelId = rt.Def.Id;
            rng = new System.Random(levelId == "ice" ? 1337 : levelId == "corridor" ? 4242 : 9001);
            cam = ctx != null && ctx.Camera != null ? ctx.Camera.Camera : Camera.main;

            switch (levelId)
            {
                case "ice":
                    tintColor = new Color(0.24f, 0.40f, 0.85f, 0.085f);
                    vignetteColor = new Color(0.02f, 0.05f, 0.12f, 0.30f);
                    break;
                case "corridor":
                    tintColor = new Color(0.60f, 0.40f, 0.20f, 0.055f);
                    vignetteColor = new Color(0.03f, 0.02f, 0.01f, 0.34f);
                    break;
                case "cabinet":
                    tintColor = new Color(0.85f, 0.52f, 0.18f, 0.070f);
                    vignetteColor = new Color(0.07f, 0.04f, 0.02f, 0.28f);
                    break;
            }

            BuildScreenLayer();
            BuildParticles();
            BuildWorldGlow(rt);
            BuildWorldDecor(rt);

            if (levelId == "cabinet")
            {
                BuildDirectorLayer(rt);
            }
        }

        void BuildScreenLayer()
        {
            var screenGo = new GameObject("CameraLayer");
            screenGo.transform.SetParent(transform, false);
            screenRoot = screenGo.transform;

            tint = Util.NewRenderer("Tint", screenRoot, TintOrder);
            tint.sprite = Art.Solid;
            tint.color = tintColor;
            tint.sharedMaterial = Art.AdditiveMaterial();
            tint.transform.localPosition = new Vector3(0f, 0f, LayerDistance);

            vignette = Util.NewRenderer("Vignette", screenRoot, VignetteOrder);
            Sprite vignetteSprite = ProceduralVignette();
            if (vignetteSprite != null)
            {
                vignette.sprite = vignetteSprite;
                vignette.color = vignetteColor;
                vignette.transform.localPosition = new Vector3(0f, 0f, 0.02f);
            }
            else
            {
                vignette.gameObject.SetActive(false);
            }

            FollowCamera();
        }

        void BuildParticles()
        {
            int count;
            switch (levelId)
            {
                case "ice":
                    count = 108;
                    break;
                case "corridor":
                    count = 58;
                    break;
                default:
                    count = 66;
                    break;
            }

            particles = new Particle[count];
            for (int i = 0; i < count; i++)
            {
                var sr = Util.NewRenderer("P" + i, screenRoot, ParticleOrder);
                sr.sprite = Art.Glow;
                sr.sharedMaterial = Art.AdditiveMaterial();
                sr.transform.localPosition = new Vector3(0f, 0f, 0.05f);

                var particle = new Particle
                {
                    Renderer = sr,
                    X = Range(-halfWidth, halfWidth),
                    Y = Range(-halfHeight, halfHeight),
                    Phase = Range(0f, Mathf.PI * 2f),
                    Mode = levelId == "cabinet" ? 2 : levelId == "corridor" ? 1 : 0
                };

                switch (levelId)
                {
                    case "ice":
                        if (i < 22)
                        {
                            // Крупные мягкие хлопья (объём).
                            particle.Size = Range(0.28f, 0.62f);
                            particle.Speed = Range(0.5f, 1.2f);
                            particle.Sway = Range(0.3f, 0.8f);
                            particle.BaseAlpha = Range(0.035f, 0.080f);
                        }
                        else
                        {
                            particle.Size = Range(0.035f, 0.10f);
                            particle.Speed = Range(1.1f, 2.9f);
                            particle.Sway = Range(0.2f, 0.7f);
                            particle.BaseAlpha = Range(0.35f, 0.70f);
                        }

                        particle.Color = new Color(0.82f, 0.90f, 1f, 1f);
                        break;
                    case "corridor":
                        particle.Size = Range(0.03f, 0.09f);
                        particle.Speed = Range(0.2f, 0.6f);
                        particle.Sway = Range(0.3f, 1f);
                        particle.BaseAlpha = Range(0.10f, 0.26f);
                        particle.Color = new Color(0.95f, 0.82f, 0.62f, 1f);
                        break;
                    default:
                        particle.Size = Range(0.04f, 0.10f);
                        particle.Speed = Range(0.6f, 2.0f);
                        particle.Sway = Range(0.15f, 0.5f);
                        particle.BaseAlpha = Range(0.25f, 0.60f);
                        particle.Color = new Color(1f, 0.72f, 0.32f, 1f);
                        break;
                }

                sr.transform.localScale = new Vector3(particle.Size, particle.Size, 1f);
                sr.transform.localPosition = new Vector3(particle.X, particle.Y, 0.05f);
                sr.color = WithAlpha(particle.Color, particle.BaseAlpha);
                particles[i] = particle;
            }
        }

        // ------------------------------------------------------------------ world: свечения

        void BuildWorldGlow(LevelRuntime rt)
        {
            float width = rt.Width;
            float top = rt.Height;

            switch (levelId)
            {
                case "ice":
                {
                    // Северное сияние / морозные полосы у потолка.
                    for (int i = 0; i < 7; i++)
                    {
                        float x = width * (0.07f + i * 0.145f);
                        float y = top - 2.2f - (i % 3) * 0.7f;
                        AddGlow(new Vector2(x, y), new Vector2(19f, 5.5f),
                            WithAlpha(new Color(0.55f, 0.80f, 1f), 0.11f), Sorting.BackdropMid + 3);
                    }

                    // Холодные источники света вдоль зала.
                    float[] xs = { 0.08f, 0.23f, 0.38f, 0.53f, 0.68f, 0.83f, 0.95f };
                    for (int i = 0; i < xs.Length; i++)
                    {
                        AddLight(new Vector2(width * xs[i], top - 3.2f),
                            new Color(0.62f, 0.82f, 1f), 13f, i == 3 ? 1.5f : 1.05f,
                            0.55f + i * 0.13f, 0.6f);
                    }

                    // Ледяная арка за спиной босса и «дворец в глубине».
                    float bossX = FindBossX(rt, 0.88f * width);
                    AddGlow(new Vector2(bossX, 4.4f), new Vector2(14f, 7f),
                        WithAlpha(new Color(0.6f, 0.82f, 1f), 0.10f), Sorting.BackdropMid + 4);
                    AddLight(new Vector2(bossX, 5.6f), new Color(0.70f, 0.86f, 1f), 15f, 1.8f, 0f, 0.4f);
                    AddFrozenArch(bossX, rt);
                    AddGlow(new Vector2(width * 0.5f, top * 0.55f), new Vector2(width * 0.9f, top * 0.5f),
                        WithAlpha(new Color(0.35f, 0.55f, 0.95f), 0.05f), Sorting.BackdropMid + 2);
                    break;
                }

                case "corridor":
                {
                    for (int i = 0; i < 5; i++)
                    {
                        float x = width * (0.1f + i * 0.2f);
                        AddGlow(new Vector2(x, top - 3.4f), new Vector2(9f, 4f),
                            WithAlpha(new Color(1f, 0.72f, 0.42f), 0.10f), Sorting.BackdropMid + 3);
                        AddLight(new Vector2(x, top - 4.2f), new Color(1f, 0.74f, 0.46f),
                            9f, 0.85f, i * 1.7f, 1.1f);
                    }

                    // Косые пыльные лучи из-за кулис.
                    for (int i = 0; i < 3; i++)
                    {
                        var beam = AddGlow(new Vector2(width * (0.25f + i * 0.25f), top - 5.5f),
                            new Vector2(13f, 2.2f),
                            WithAlpha(new Color(1f, 0.82f, 0.55f), 0.045f), Sorting.BackdropMid + 2);
                        beam.transform.localRotation = Quaternion.Euler(0f, 0f, -18f + i * 8f);
                    }

                    break;
                }

                default:
                {
                    // Кабинет: тёплые пятна и канделябры вдоль стен.
                    for (int i = 0; i < 5; i++)
                    {
                        float x = width * (0.12f + i * 0.19f);
                        AddGlow(new Vector2(x, top - 3.6f), new Vector2(10f, 5f),
                            WithAlpha(new Color(1f, 0.70f, 0.34f), 0.10f), Sorting.BackdropMid + 3);
                        AddLight(new Vector2(x, top - 4.4f), new Color(1f, 0.72f, 0.42f),
                            10f, 1.0f, i * 2.1f, 1.6f);
                    }

                    float bossX = FindBossX(rt, 0.66f * width);
                    AddGlow(new Vector2(bossX, 5.2f), new Vector2(16f, 8f),
                        WithAlpha(new Color(1f, 0.72f, 0.38f), 0.10f), Sorting.BackdropMid + 4);

                    // Красная дорожка и золотая рампа арены.
                    BuildCarpet(rt, bossX);
                    break;
                }
            }
        }

        SpriteRenderer AddGlow(Vector2 position, Vector2 scale, Color color, int order)
        {
            var sr = Util.NewRenderer("AmbienceGlow", transform, order);
            sr.sprite = Art.Glow;
            sr.transform.position = new Vector3(position.x, position.y, 0f);
            sr.transform.localScale = new Vector3(scale.x, scale.y, 1f);
            sr.color = color;
            sr.sharedMaterial = Art.AdditiveMaterial();
            return sr;
        }

        void AddLight(Vector2 position, Color color, float radius, float intensity, float phase, float speed)
        {
            Light2D light = LightingRig.CreatePoint(transform, position, color, radius, intensity);
            if (light == null)
            {
                return;
            }

            flicker.Add(new FlickerLight
            {
                Light = light,
                Base = intensity,
                Phase = phase,
                Speed = speed
            });
        }

        // ------------------------------------------------------------------ world: декор

        void BuildWorldDecor(LevelRuntime rt)
        {
            switch (levelId)
            {
                case "ice":
                    BuildIceDecor(rt);
                    break;
                case "corridor":
                    BuildCorridorDecor(rt);
                    break;
                case "cabinet":
                    BuildCabinetDecor(rt);
                    break;
            }
        }

        /// <summary>Кристаллы, сталактиты, ледяные колонны и висящие куклы дворца.</summary>
        void BuildIceDecor(LevelRuntime rt)
        {
            int[] crystalColumns = { 7, 19, 31, 40, 47, 57, 66, 75, 84, 96, 103, 112, 121, 131, 143, 153 };
            for (int i = 0; i < crystalColumns.Length; i++)
            {
                int column = crystalColumns[i];
                Vector2 floor;
                if (!FindFloor(rt, column, out floor))
                {
                    continue;
                }

                AddCrystalCluster(floor, i);
            }

            // Сталактиты под потолком — «ледяные зубы» дворца.
            for (int i = 0; i < 14; i++)
            {
                int column = 6 + i * 11;
                float x = column + rng.Next(-3, 4);
                float y = rt.Height - 0.7f - rng.Next(0, 3) * 0.5f;
                float scale = 0.55f + (float)rng.NextDouble() * 0.9f;
                var shard = AddSprite(BiomeTheme.HazardSprite(levelId), new Vector3(x, y, 0f),
                    new Vector2(scale, scale * (1.2f + (float)rng.NextDouble())),
                    WithAlpha(new Color(0.66f, 0.84f, 1f), 0.75f), Sorting.BackdropMid + 5);
                shard.transform.localRotation = Quaternion.Euler(0f, 0f, 180f + rng.Next(-8, 9));
            }

            // Замёрзшие куклы в глубине зала.
            int[] puppetColumns = { 24, 70, 118, 139, 151 };
            for (int i = 0; i < puppetColumns.Length; i++)
            {
                float x = puppetColumns[i];
                var puppet = AddSprite("props/prop_puppet_hanging", new Vector3(x, rt.Height - 3.4f, 0f),
                    new Vector2(1.35f, 1.35f), new Color(0.62f, 0.76f, 0.96f, 0.85f),
                    Sorting.DecorBack + 3);
                AddSway(puppet.transform, 0.35f + i * 0.17f, 5f);
                AddGlow(new Vector2(x, rt.Height - 4.2f), new Vector2(4f, 3f),
                    WithAlpha(new Color(0.6f, 0.82f, 1f), 0.06f), Sorting.BackdropMid + 5);
            }
        }

        /// <summary>Кулисы, висящие куклы и шестерни закулисья.</summary>
        void BuildCorridorDecor(LevelRuntime rt)
        {
            int[] columns = { 12, 34, 58, 84, 104 };
            for (int i = 0; i < columns.Length; i++)
            {
                var puppet = AddSprite("props/prop_puppet_hanging",
                    new Vector3(columns[i], rt.Height - 2.6f, 0f),
                    new Vector2(1.15f + (i % 2) * 0.22f, 1.15f + (i % 2) * 0.22f),
                    new Color(0.82f, 0.70f, 0.58f, 0.85f), Sorting.DecorBack + 3);
                AddSway(puppet.transform, 0.6f + i * 0.23f, 7f);
            }

            int[] gearColumns = { 20, 52, 90, 111 };
            for (int i = 0; i < gearColumns.Length; i++)
            {
                var gear = AddSprite("props/prop_gear",
                    new Vector3(gearColumns[i], rt.Height - 5.2f - (i % 2) * 1.4f, 0f),
                    new Vector2(2.2f, 2.2f), new Color(0.52f, 0.46f, 0.40f, 0.9f),
                    Sorting.DecorBack + 2);
                AddSway(gear.transform, i * 0.9f, 3f);
            }
        }

        /// <summary>Портьеры, канделябры, шестерни и куклы кабинета режиссёра.</summary>
        void BuildCabinetDecor(LevelRuntime rt)
        {
            // Старые тайловые занавесы убраны: живописный bg_cabinet уже содержит портьеры,
            // а полупрозрачные полотна перекрывали стол и камин.

            int[] candleColumns = { 17, 29, 49 };
            for (int i = 0; i < candleColumns.Length; i++)
            {
                Vector2 floor;
                if (!FindFloor(rt, candleColumns[i], out floor))
                {
                    continue;
                }

                var candelabra = AddSprite("env/chandelier", new Vector3(floor.x, floor.y + 1.7f, 0f),
                    new Vector2(0.9f, 1.5f), new Color(1f, 0.86f, 0.62f, 0.95f),
                    Sorting.DecorBack + 4);
                AddSway(candelabra.transform, 0.4f + i * 0.5f, 2.5f);
                AddGlow(new Vector2(floor.x, floor.y + 2.1f), new Vector2(3.4f, 3.4f),
                    WithAlpha(new Color(1f, 0.76f, 0.42f), 0.16f), Sorting.Lighting - 1);
                AddLight(new Vector2(floor.x, floor.y + 2.2f), new Color(1f, 0.74f, 0.42f),
                    6f, 1.15f, i * 1.3f, 4.2f);
            }

            int[] gearColumns = { 22, 38, 47, 53 };
            for (int i = 0; i < gearColumns.Length; i++)
            {
                var gear = AddSprite("props/prop_gear",
                    new Vector3(gearColumns[i], rt.Height - 5.6f - (i % 2) * 1.2f, 0f),
                    new Vector2(2.3f, 2.3f), new Color(0.56f, 0.46f, 0.34f, 0.85f),
                    Sorting.DecorBack + 2);
                AddSway(gear.transform, i * 0.7f, 2f);
            }

            float bossX = FindBossX(rt, 0.66f * rt.Width);
            AddHangingPuppet(bossX - 4.5f, rt.Height - 3.2f, 1.35f);
            AddHangingPuppet(bossX + 4.5f, rt.Height - 3.2f, 1.35f);

            // Тёплая «рампа» под ареной (поверх досок пола, но за персонажами).
            Vector2 bossFloor;
            if (FindFloor(rt, Mathf.RoundToInt(bossX), out bossFloor))
            {
                Art.Tiled("env/plank", transform, new Vector2(22f, 0.18f),
                    new Vector3(bossX, bossFloor.y + 0.16f, 0f), Sorting.Level + 1,
                    new Color(0.90f, 0.72f, 0.44f));
            }
        }

        void BuildCarpet(LevelRuntime rt, float bossX)
        {
            Vector2 floor;
            if (!FindFloor(rt, Mathf.RoundToInt(bossX), out floor))
            {
                return;
            }

            float center = Mathf.Clamp(bossX, 20f, rt.Width - 20f);
            // Дорожка лежит ПОВЕРХ досок пола, но ПОД персонажами и боссом.
            Art.Tiled("env/curtain", transform, new Vector2(34f, 0.5f),
                new Vector3(center, floor.y + 0.16f, 0f), Sorting.Level + 2,
                new Color(0.52f, 0.20f, 0.24f, 0.92f));
            Art.Tiled("env/plank", transform, new Vector2(34f, 0.1f),
                new Vector3(center, floor.y + 0.42f, 0f), Sorting.Level + 3,
                new Color(0.92f, 0.76f, 0.46f));
        }

        void AddFrozenArch(float bossX, LevelRuntime rt)
        {
            // Старые колонны и морозная портьера убраны: живописный bg_ice уже содержит
            // собственную ледяную арку; полупрозрачная портьера перекрывала трон и окно.

            // Кристаллы у трона.
            Vector2 floor;
            if (FindFloor(rt, Mathf.RoundToInt(bossX), out floor))
            {
                // Ледяная «рампа»: холодное свечение по полу арены.
                AddGlow(floor + new Vector2(0f, 0.35f), new Vector2(17f, 2.6f),
                    WithAlpha(new Color(0.62f, 0.84f, 1f), 0.12f), Sorting.Lighting - 1);

                for (int i = -2; i <= 2; i++)
                {
                    float scale = 0.8f + Mathf.Abs(i) * 0.25f;
                    AddSprite(BiomeTheme.HazardSprite(levelId), new Vector3(floor.x + i * 1.15f, floor.y, 0f),
                        new Vector2(scale, scale * 1.6f), new Color(0.72f, 0.90f, 1f, 0.95f),
                        Sorting.DecorBack + 6).transform.localRotation =
                        Quaternion.Euler(0f, 0f, i * 11f);
                }
            }
        }

        void AddCrystalCluster(Vector2 floor, int seedOffset)
        {
            int shards = 3 + rng.Next(0, 3);
            for (int i = 0; i < shards; i++)
            {
                float offsetX = ((float)rng.NextDouble() - 0.5f) * 2.2f;
                float scale = 0.55f + (float)rng.NextDouble() * 1.25f;
                var shard = AddSprite(BiomeTheme.HazardSprite(levelId),
                    new Vector3(floor.x + offsetX, floor.y, 0f),
                    new Vector2(scale, scale * (1.3f + (float)rng.NextDouble() * 1.1f)),
                    WithAlpha(new Color(0.74f, 0.90f, 1f), 0.85f + (float)rng.NextDouble() * 0.12f),
                    Sorting.DecorBack + 6);
                shard.transform.localRotation =
                    Quaternion.Euler(0f, 0f, (float)rng.NextDouble() * 22f - 11f);
            }

            AddGlow(floor + new Vector2(0f, 0.4f), new Vector2(3.2f, 1.6f),
                WithAlpha(new Color(0.62f, 0.84f, 1f), 0.10f + (seedOffset % 3) * 0.015f),
                Sorting.Lighting - 1);
        }

        void AddHangingPuppet(float x, float y, float scale)
        {
            var puppet = AddSprite("props/prop_puppet_hanging", new Vector3(x, y, 0f),
                new Vector2(scale, scale), new Color(0.88f, 0.76f, 0.62f, 0.9f),
                Sorting.DecorBack + 3);
            AddSway(puppet.transform, x * 0.13f, 4f);
        }

        // ------------------------------------------------------------------ helpers

        SpriteRenderer AddSprite(string path, Vector3 position, Vector2 scale, Color color, int order)
        {
            var sr = Util.NewRenderer("Ambience_" + path, transform, order);
            // Шипы/кристаллы нарисованы на маленьком холсте (как в LevelBuilder.BuildHazards):
            // PPU 64 и пивот у основания дают клетку-кристалл высотой в юнит.
            sr.sprite = (path == "env/spikes" || path.EndsWith("/hazard")) ? Art.Get(path, P.Base, 64f) : Art.Get(path, P.Center);
            sr.transform.position = position;
            sr.transform.localScale = new Vector3(scale.x, scale.y, 1f);
            sr.color = color;
            return sr;
        }

        void AddSway(Transform target, float phase, float amount)
        {
            if (target == null)
            {
                return;
            }

            sway.Add(new SwayTransform
            {
                Transform = target,
                Phase = phase,
                Amount = amount,
                BaseZ = target.localEulerAngles.z
            });
        }

        bool FindFloor(LevelRuntime rt, int column, out Vector2 floor)
        {
            floor = Vector2.zero;
            int col = Mathf.Clamp(column, 0, rt.Width - 1);
            for (int row = 1; row < rt.Height; row++)
            {
                char cell = rt.Cell(col, row);
                char below = rt.Cell(col, row + 1);
                if (cell != '#' && cell != '^' && (below == '#' || below == '='))
                {
                    floor = rt.CellFloor(col, row);
                    return true;
                }
            }

            return false;
        }

        float FindBossX(LevelRuntime rt, float fallback)
        {
            for (int row = 0; row < rt.Height; row++)
            {
                for (int col = 0; col < rt.Width; col++)
                {
                    if (rt.Cell(col, row) == 'K')
                    {
                        return rt.CellFloor(col, row).x;
                    }
                }
            }

            return fallback;
        }

        float Range(float min, float max)
        {
            return min + (float)rng.NextDouble() * (max - min);
        }

        static Color WithAlpha(Color color, float alpha)
        {
            color.a = alpha;
            return color;
        }

        // ------------------------------------------------------------------ финал: Истинный Кукловод

        /// <summary>
        /// Создаёт слои финального боя в Кабинете: затемняющую вуаль поверх фона/декора,
        /// холодную дымку, синее пламя и золотой ореол у босса. Всё — из существующих
        /// спрайтов (Art.Solid/Art.Glow) и Light2D, без новых ассетов.
        /// </summary>
        void BuildDirectorLayer(LevelRuntime rt)
        {
            float bossX = FindBossX(rt, 0.66f * rt.Width);
            Vector2 floor;
            if (!FindFloor(rt, Mathf.RoundToInt(bossX), out floor))
            {
                floor = new Vector2(bossX, rt.Height * 0.25f);
            }

            directorFallbackPos = floor;
            directorLastPos = floor;
            // Phase 5: gold-арена включает новую чёрно-золотую палитру; старый bg_director_arena
            // остаётся полностью на прежней синей палитре (fallback без изменений).
            directorGoldArena = Art.Get("env/bg_director_arena_gold", P.Center) != Art.Missing;
            directorArenaPresent = directorGoldArena || Art.Get("env/bg_director_arena", P.Center) != Art.Missing;

            directorShade = Util.NewRenderer("DirectorShade", screenRoot, DirectorShadeOrder);
            directorShade.sprite = Art.Solid;
            directorShade.sharedMaterial = UnlitScreenMaterial();
            directorShade.color = new Color(0.008f, 0.012f, 0.035f, 0f);
            directorShade.transform.localPosition = new Vector3(0f, 0f, LayerDistance);
            directorShade.gameObject.SetActive(false);

            directorMist = Util.NewRenderer("DirectorMist", screenRoot, DirectorMistOrder);
            directorMist.sprite = Art.Solid;
            directorMist.sharedMaterial = UnlitScreenMaterial();
            directorMist.color = new Color(0.03f, 0.05f, 0.11f, 0f);
            directorMist.transform.localPosition = new Vector3(0f, 0f, 0.01f);
            directorMist.gameObject.SetActive(false);

            directorFlames = new SpriteRenderer[2];
            directorFlameCores = new SpriteRenderer[2];
            for (int i = 0; i < 2; i++)
            {
                var flame = Util.NewRenderer("DirectorBlueFlame" + i, transform, Sorting.Enemy - 4);
                flame.sprite = Art.Glow;
                flame.sharedMaterial = Art.AdditiveMaterial();
                flame.color = WithAlpha(DirectorFlameOuterColor, 0f);
                flame.gameObject.SetActive(false);
                directorFlames[i] = flame;

                var core = Util.NewRenderer("DirectorBlueFlameCore" + i, transform, Sorting.Enemy - 3);
                core.sprite = Art.Glow;
                core.sharedMaterial = Art.AdditiveMaterial();
                core.color = WithAlpha(DirectorFlameCoreColor, 0f);
                core.gameObject.SetActive(false);
                directorFlameCores[i] = core;
            }

            directorBlueBed = Util.NewRenderer("DirectorBlueBed", transform, Sorting.Enemy - 5);
            directorBlueBed.sprite = Art.Glow;
            directorBlueBed.sharedMaterial = Art.AdditiveMaterial();
            directorBlueBed.color = WithAlpha(new Color(0.20f, 0.40f, 1f), 0f);
            directorBlueBed.gameObject.SetActive(false);

            directorGoldHalo = Util.NewRenderer("DirectorGoldHalo", transform, Sorting.Lighting - 1);
            directorGoldHalo.sprite = Art.Glow;
            directorGoldHalo.sharedMaterial = Art.AdditiveMaterial();
            directorGoldHalo.color = WithAlpha(DirectorGoldColor, 0f);
            directorGoldHalo.gameObject.SetActive(false);

            directorBlueLight = LightingRig.CreatePoint(transform, floor + new Vector2(0f, 1.3f),
                new Color(0.32f, 0.55f, 1f), 14f, 0f);
            directorGoldLight = LightingRig.CreatePoint(transform, floor + new Vector2(0f, 1.5f),
                DirectorGoldColor, 7.5f, 0f);
        }

        /// <summary>Плавно включает затемнение при появлении Истинного Кукловода и снимает после смерти.</summary>
        void UpdateDirectorState(float realDt)
        {
            bool fighting = DirectorFightActive;
            if (BossPuppet.Active != null)
            {
                directorLastPos = BossPuppet.Active.Position;
            }

            float target = fighting ? 1f : 0f;
            float speed = 1f / (fighting ? DirectorFadeInTime : DirectorFadeOutTime);
            directorWeight = Mathf.MoveTowards(directorWeight, target, Mathf.Max(0f, realDt) * speed);
        }

        /// <summary>Применяет вес финального боя к затемнению, синему пламени, золоту и свету.</summary>
        void ApplyDirectorAtmosphere()
        {
            float w = directorWeight;
            bool on = w > 0.001f;

            SetActiveIfNeeded(directorShade, on);
            SetActiveIfNeeded(directorMist, on);
            SetActiveIfNeeded(directorBlueBed, on);
            SetActiveIfNeeded(directorGoldHalo, on);
            for (int i = 0; i < directorFlames.Length; i++)
            {
                SetActiveIfNeeded(directorFlames[i], on);
                SetActiveIfNeeded(directorFlameCores[i], on);
            }

            if (directorShade != null)
            {
                // Phase 5: с живописной ареной вуаль ослаблена (0.34 вместо 0.74), чтобы арену было видно.
                float shadeAlpha = directorArenaPresent ? DirectorShadeAlphaWithArena : DirectorShadeAlpha;
                Color shadeColor = directorGoldArena ? DirectorArenaShadeColor : new Color(0.008f, 0.012f, 0.035f, 1f);
                directorShade.color = new Color(shadeColor.r, shadeColor.g, shadeColor.b, shadeAlpha * w);
            }

            if (directorMist != null)
            {
                // Phase 5: на чёрно-золотой арене — только тёплый дым-подсвет, без синевы.
                float mistAlpha = directorGoldArena ? 0.035f : (directorArenaPresent ? 0.10f : DirectorMistAlpha);
                Color mistColor = directorGoldArena ? DirectorArenaMistColor : new Color(0.03f, 0.05f, 0.11f, 1f);
                directorMist.color = new Color(mistColor.r, mistColor.g, mistColor.b, mistAlpha * w);
            }

            Vector2 p = directorLastPos;

            if (directorBlueBed != null)
            {
                float bedPulse = 0.85f + 0.15f * Mathf.Sin(time * 3.4f);
                directorBlueBed.transform.position = new Vector3(p.x, p.y + 0.25f, 0f);
                directorBlueBed.transform.localScale = new Vector3(7.2f, 1.9f * bedPulse, 1f);
                Color bedColor = directorGoldArena ? new Color(1f, 0.62f, 0.22f, 1f) : new Color(0.20f, 0.40f, 1f, 1f);
                directorBlueBed.color = WithAlpha(bedColor, (directorGoldArena ? 0.16f : 0.26f) * w * bedPulse);
            }

            for (int i = 0; i < directorFlames.Length; i++)
            {
                SpriteRenderer flame = directorFlames[i];
                SpriteRenderer core = directorFlameCores[i];
                float side = i == 0 ? -1f : 1f;
                float ph = i * 2.1f;
                float pulse = 0.82f + 0.18f * Mathf.Sin(time * 6.4f + ph)
                                     + 0.08f * Mathf.Sin(time * 13.1f + ph * 2.3f);
                float sway = Mathf.Sin(time * 2.2f + ph) * 0.22f;

                if (flame != null)
                {
                    flame.transform.position = new Vector3(
                        p.x + side * 2.15f + sway,
                        p.y + 1.45f + Mathf.Sin(time * 3.1f + ph) * 0.10f, 0f);
                    flame.transform.localScale = new Vector3(2.5f * (0.90f + 0.10f * pulse), 4.8f * pulse, 1f);
                    Color flameColor = directorGoldArena ? DirectorArenaFlameOuterColor : DirectorFlameOuterColor;
                    flame.color = WithAlpha(flameColor, 0.34f * w * pulse);
                }

                if (core != null)
                {
                    core.transform.position = new Vector3(
                        p.x + side * 2.02f + sway * 0.6f,
                        p.y + 1.20f + Mathf.Sin(time * 4.3f + ph) * 0.08f, 0f);
                    core.transform.localScale = new Vector3(1.05f * pulse, 2.6f * (0.86f + 0.14f * pulse), 1f);
                    Color coreColor = directorGoldArena ? DirectorArenaFlameCoreColor : DirectorFlameCoreColor;
                    core.color = WithAlpha(coreColor, 0.50f * w * pulse);
                }
            }

            if (directorGoldHalo != null)
            {
                float haloPulse = 0.88f + 0.12f * Mathf.Sin(time * 3.7f + 0.7f);
                directorGoldHalo.transform.position = new Vector3(p.x, p.y + 1.55f, 0f);
                directorGoldHalo.transform.localScale = new Vector3(5.8f * haloPulse, 6.6f * haloPulse, 1f);
                directorGoldHalo.color = WithAlpha(DirectorGoldColor, (directorGoldArena ? 0.27f : 0.22f) * w * haloPulse);
            }

            if (directorBlueLight != null)
            {
                directorBlueLight.transform.position = new Vector3(p.x, p.y + 1.35f, 0f);
                // Phase 5: на золотой арене бывший синий свет становится тёплой контровой подсветкой.
                directorBlueLight.color = directorGoldArena ? new Color(1f, 0.70f, 0.34f, 1f) : new Color(0.32f, 0.55f, 1f, 1f);
                float blueIntensity = directorGoldArena ? 0.5f : (directorArenaPresent ? 0.9f : 2.4f);
                directorBlueLight.intensity = blueIntensity * w * (0.82f + 0.18f * Mathf.Sin(time * 5.3f));
            }

            if (directorGoldLight != null)
            {
                directorGoldLight.transform.position = new Vector3(p.x, p.y + 1.55f, 0f);
                directorGoldLight.intensity = (directorGoldArena ? 2.8f : 2.0f) * w * (0.85f + 0.15f * Mathf.Sin(time * 3.1f + 1.1f));
            }
        }

        static void SetActiveIfNeeded(SpriteRenderer renderer, bool on)
        {
            if (renderer != null && renderer.gameObject.activeSelf != on)
            {
                renderer.gameObject.SetActive(on);
            }
        }

        static Material UnlitScreenMaterial()
        {
            if (unlitScreenMaterial != null)
            {
                return unlitScreenMaterial;
            }

            Shader shader = Shader.Find("Sprites/Default");
            if (shader == null)
            {
                shader = Shader.Find("Unlit/Transparent");
            }

            if (shader == null)
            {
                return null;
            }

            unlitScreenMaterial = new Material(shader);
            unlitScreenMaterial.name = "Puppeteers_DirectorShade";
            return unlitScreenMaterial;
        }

        /// <summary>Процедурная виньетка (без PNG-файла): прозрачный центр → тёмные края.</summary>
        static Sprite ProceduralVignette()
        {
            if (cachedVignette != null)
            {
                return cachedVignette;
            }

            const int size = VignetteSize;
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.name = "proc_vignette";
            var px = new Color32[size * size];
            Vector2 c = new Vector2((size - 1) * 0.5f, (size - 1) * 0.5f);
            float r = size * 0.5f;
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float d = Vector2.Distance(new Vector2(x, y), c) / r;
                    float a = Mathf.Clamp01((d - 0.55f) / 0.45f);
                    a = a * a * (3f - 2f * a);
                    px[y * size + x] = new Color32(0, 0, 0, (byte)(a * 255f));
                }
            }

            tex.SetPixels32(px);
            tex.Apply();
            tex.filterMode = FilterMode.Bilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            cachedVignette = Sprite.Create(tex, new Rect(0, 0, size, size), P.Center, size, 0,
                SpriteMeshType.FullRect);
            return cachedVignette;
        }

        static Sprite cachedVignette;

        // ------------------------------------------------------------------ update

        void FollowCamera()
        {
            if (cam == null)
            {
                cam = Camera.main;
            }

            if (cam == null || screenRoot == null)
            {
                return;
            }

            screenRoot.SetPositionAndRotation(new Vector3(cam.transform.position.x, cam.transform.position.y, 0f), Quaternion.identity);
            halfHeight = cam.orthographicSize;
            halfWidth = halfHeight * Mathf.Max(0.1f, cam.aspect);

            if (tint != null)
            {
                // Art.Solid — 4x4 юнита, поэтому localScale = размер экрана / 4.
                tint.transform.localScale = new Vector3(halfWidth * 2.2f / 4f, halfHeight * 2.2f / 4f, 1f);
            }

            if (vignette != null)
            {
                // Процедурная виньетка — 1x1 юнит.
                vignette.transform.localScale = new Vector3(halfWidth * 2.1f, halfHeight * 2.1f, 1f);
            }

            if (directorShade != null)
            {
                // Art.Solid — 4x4 юнита: вуаль с запасом 15% на сдвиг/дрожание камеры.
                directorShade.transform.localScale = new Vector3(halfWidth * 2.3f / 4f, halfHeight * 2.3f / 4f, 1f);
            }

            if (directorMist != null)
            {
                directorMist.transform.localScale = new Vector3(halfWidth * 2.2f / 4f, halfHeight * 2.2f / 4f, 1f);
            }
        }

        /// <summary>Phase 4: ShotRunner меняет aspect камеры под 1600×900 — сразу пересчитать экранные слои.</summary>
        public void ForceLayoutNow()
        {
            FollowCamera();
        }

        void LateUpdate()
        {
            FollowCamera();
        }

        void Update()
        {
            // Вес финального боя считаем по unscaled-времени: затемнение должно
            // появляться/сниматься даже во время паузы или слоу-мо.
            float realDt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (levelId == "cabinet")
            {
                UpdateDirectorState(realDt);
            }

            float dt = Time.deltaTime;
            if (dt <= 0f)
            {
                if (levelId == "cabinet")
                {
                    ApplyDirectorAtmosphere();
                }

                return;
            }

            time += dt;

            // Частицы в camera-space.
            for (int i = 0; i < particles.Length; i++)
            {
                Particle p = particles[i];
                if (p.Renderer == null)
                {
                    continue;
                }

                float alpha;
                if (p.Mode == 0)
                {
                    p.Y -= p.Speed * dt;
                    p.X += Mathf.Sin(time * 0.9f + p.Phase) * p.Sway * dt;
                    if (p.Y < -halfHeight - 1.5f)
                    {
                        p.Y = halfHeight + Range(0f, 1.5f);
                        p.X = Range(-halfWidth, halfWidth);
                    }

                    alpha = p.BaseAlpha * (0.72f + 0.28f * Mathf.Sin(time * 1.7f + p.Phase));
                }
                else if (p.Mode == 1)
                {
                    p.Y += p.Speed * 0.35f * dt;
                    p.X += p.Speed * 0.55f * dt;
                    if (p.X > halfWidth + 1.5f)
                    {
                        p.X = -halfWidth - 0.8f;
                        p.Y = Range(-halfHeight, halfHeight);
                    }

                    if (p.Y > halfHeight + 1.5f)
                    {
                        p.Y = -halfHeight - 0.8f;
                    }

                    alpha = p.BaseAlpha * (0.55f + 0.45f * Mathf.Sin(time * 0.7f + p.Phase));
                }
                else
                {
                    p.Y += p.Speed * dt;
                    p.X += Mathf.Sin(time * 1.6f + p.Phase) * p.Sway * dt;
                    if (p.Y > halfHeight + 1.5f)
                    {
                        p.Y = -halfHeight - Range(0f, 1.2f);
                        p.X = Range(-halfWidth, halfWidth);
                    }

                    alpha = p.BaseAlpha * (0.40f + 0.60f * Mathf.Abs(Mathf.Sin(time * 2.4f + p.Phase)));
                }

                p.Renderer.transform.localPosition = new Vector3(p.X, p.Y, 0.05f);
                Color particleColor = p.Color;
                float particleAlpha = Mathf.Clamp01(alpha);
                if (levelId == "cabinet" && directorWeight > 0.001f)
                {
                    // Угли Кабинета в финальном бою становятся холодными синими искрами.
                    Color emberColor = directorGoldArena ? DirectorArenaEmberColor : DirectorEmberColor;
                    particleColor = Color.Lerp(p.Color, emberColor, directorWeight * 0.9f);
                    particleAlpha = Mathf.Clamp01(particleAlpha * (1f + 0.8f * directorWeight));
                }

                p.Renderer.color = WithAlpha(particleColor, particleAlpha);
                particles[i] = p;
            }

            // Мерцание источников: свечи/угли чаще, лёд — медленный шиммер.
            for (int i = 0; i < flicker.Count; i++)
            {
                FlickerLight f = flicker[i];
                if (f.Light == null)
                {
                    continue;
                }

                float wave = Mathf.Sin(time * f.Speed + f.Phase) * 0.5f
                             + Mathf.Sin(time * f.Speed * 2.7f + f.Phase * 1.7f) * 0.25f;
                // В финальном бою приглушаем тёплые источники (свечи/канделябры), чтобы
                // главным светом стали синее пламя и золото у Кукловода.
                float ambient = levelId == "cabinet" ? Mathf.Lerp(1f, directorGoldArena ? 0.72f : (directorArenaPresent ? 0.55f : 0.28f), directorWeight) : 1f;
                f.Light.intensity = Mathf.Max(0.12f, f.Base * ambient * (0.84f + wave * 0.16f));
            }

            // Лёгкое покачивание кукол/шестерен.
            for (int i = 0; i < sway.Count; i++)
            {
                SwayTransform s = sway[i];
                if (s.Transform == null)
                {
                    continue;
                }

                float angle = Mathf.Sin(time * 0.55f + s.Phase) * s.Amount;
                s.Transform.localRotation = Quaternion.Euler(0f, 0f, s.BaseZ + angle);
            }

            // Тихий пульс экранного тинта (дыхание локации).
            if (tint != null)
            {
                Color baseTint = tintColor;
                if (levelId == "cabinet" && directorWeight > 0.001f)
                {
                    Color targetTint = directorGoldArena ? DirectorArenaTintColor
                        : (directorArenaPresent ? new Color(0.16f, 0.32f, 0.85f, 0.04f) : DirectorTintColor);
                    baseTint = Color.Lerp(tintColor, targetTint, directorWeight);
                }

                float pulse = 0.90f + 0.10f * Mathf.Sin(time * 0.35f + 1.2f);
                tint.color = WithAlpha(baseTint, baseTint.a * pulse);
            }

            if (vignette != null && levelId == "cabinet")
            {
                // В финальном бою — глубокая холодная виньетка (фокус на Кукловоде).
                Color fightVignette = directorGoldArena ? DirectorArenaVignetteColor : DirectorVignetteColor;
                vignette.color = directorWeight > 0.001f
                    ? Color.Lerp(vignetteColor, fightVignette, directorWeight)
                    : vignetteColor;
            }

            if (levelId == "cabinet")
            {
                ApplyDirectorAtmosphere();
            }
        }
    }
}
