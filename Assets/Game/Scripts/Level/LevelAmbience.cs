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
            ambience.Build(rt, ctx);
            return ambience;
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
                    vignetteColor = new Color(0.02f, 0.05f, 0.12f, 0.55f);
                    break;
                case "corridor":
                    tintColor = new Color(0.60f, 0.40f, 0.20f, 0.055f);
                    vignetteColor = new Color(0.03f, 0.02f, 0.01f, 0.66f);
                    break;
                case "cabinet":
                    tintColor = new Color(0.85f, 0.52f, 0.18f, 0.070f);
                    vignetteColor = new Color(0.07f, 0.04f, 0.02f, 0.52f);
                    break;
            }

            BuildScreenLayer();
            BuildParticles();
            BuildWorldGlow(rt);
            BuildWorldDecor(rt);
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
                var shard = AddSprite("env/spikes", new Vector3(x, y, 0f),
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
            // Занавесы в глубине кабинета (существующий env/curtain, тёплый тинт).
            for (int i = 0; i < 4; i++)
            {
                float x = 16f + i * 11f;
                var curtain = Art.Tiled("env/curtain", transform, new Vector2(3.4f, rt.Height * 0.8f),
                    new Vector3(x, rt.Height * 0.42f, 0f), Sorting.BackdropMid + 1,
                    new Color(0.72f, 0.52f, 0.46f, 0.75f));
                curtain.name = "AmbienceCurtain";
            }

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
            // Две ледяные колонны + морозная портьера за спиной босса.
            for (int side = -1; side <= 1; side += 2)
            {
                AddSprite("env/pillar", new Vector3(bossX + side * 6.5f, 2.2f, 0f),
                    new Vector2(1.15f, 1.35f), new Color(0.70f, 0.82f, 0.98f, 0.95f),
                    Sorting.DecorBack + 5);
            }

            Art.Tiled("env/curtain", transform, new Vector2(9.5f, rt.Height * 0.72f),
                new Vector3(bossX, rt.Height * 0.38f, 0f), Sorting.BackdropMid + 2,
                new Color(0.46f, 0.62f, 0.86f, 0.8f));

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
                    AddSprite("env/spikes", new Vector3(floor.x + i * 1.15f, floor.y, 0f),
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
                var shard = AddSprite("env/spikes",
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
            sr.sprite = path == "env/spikes" ? Art.Get(path, P.Base, 64f) : Art.Get(path, P.Center);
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
        }

        void LateUpdate()
        {
            FollowCamera();
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f)
            {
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
                p.Renderer.color = WithAlpha(p.Color, Mathf.Clamp01(alpha));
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
                f.Light.intensity = Mathf.Max(0.15f, f.Base * (0.84f + wave * 0.16f));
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
                float pulse = 0.90f + 0.10f * Mathf.Sin(time * 0.35f + 1.2f);
                tint.color = WithAlpha(tintColor, tintColor.a * pulse);
            }
        }
    }
}
