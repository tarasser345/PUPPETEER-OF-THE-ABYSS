using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Живописный фон локации. Основной режим — «циклорама»: уникальная картина 16:9
    /// (env/bg_&lt;id&gt;) привязана к камере и закрывает весь кадр, без вертикальных и
    /// горизонтальных повторов, с очень мягким ограниченным параллаксом. Старый
    /// тайловый painted-фон сохранён как безопасный fallback, пока нового файла нет.
    /// </summary>
    [DefaultExecutionOrder(11000)]
    public class ParallaxBackdrop : MonoBehaviour
    {
        const float TargetAspect = 16f / 9f;
        const float Overscan = 1.10f;
        const float MaxDriftX = 0.85f;
        const float MaxDriftY = 0.30f;

        // Фаза 2: приглушение живописи (~22%), лёгкая дымка и опциональный передний план.
        const float ArtBrightness = 0.80f;          // 0.80 x лёгкая дымка ~= -25% яркости фона
        const float HazeAlpha = 0.07f;
        const float ForegroundOverscan = 1.10f;
        const float ForegroundDriftMul = 1.20f;     // 1.15–1.25x к параллаксу фона
        const int ForegroundOrder = Sorting.Hud - 10; // 90: поверх персонажей/эффектов, под HUD и виньеткой (99)

        Transform far;
        Transform mid;
        Camera cam;
        Vector3 farBase;
        Vector3 midBase;
        Vector3 center;

        SpriteRenderer neonArt;
        float neonWidth = 1f;
        float neonHeight = 1f;
        float anchorX;
        float anchorY;
        bool hasNeon;
        float baseCameraSize = 7.4f;
        string levelId = "";

        // W5: живописная арена Истинного Кукловода (env/bg_director_arena.png), кроссфейд по весу финала.
        SpriteRenderer arenaArt;
        float arenaWidth = 1f;
        float arenaHeight = 1f;
        float directorArenaWeight;

        SpriteRenderer artHaze;
        SpriteRenderer foreground;
        float foregroundWidth = 1f;
        float foregroundHeight = 1f;
        string foregroundKey = "";
        static Material unlitSpriteMaterial;

        public static ParallaxBackdrop Active { get; private set; }

        /// <summary>Активен ли новый живописный фон (иначе — legacy painted fallback).</summary>
        public bool UsesNewArt { get { return hasNeon; } }

        /// <summary>Найден ли фон финальной арены env/bg_director_arena.png (W5).</summary>
        public bool HasDirectorArena { get { return arenaArt != null; } }

        /// <summary>0..1: текущий вес кроссфейда на bg_director_arena (из LevelAmbience.DirectorWeight).</summary>
        public float DirectorArenaWeight { get { return directorArenaWeight; } }

        /// <summary>Найден ли передний план env/fg_*.png.</summary>
        public bool HasForeground { get { return foreground != null; } }

        /// <summary>Ключ загруженного переднего плана (для проверок/CDN).</summary>
        public string ForegroundKey { get { return foregroundKey; } }

        public static ParallaxBackdrop Create(LevelRuntime rt)
        {
            var go = new GameObject("Backdrop");
            go.transform.SetParent(rt.Root, false);
            var backdrop = go.AddComponent<ParallaxBackdrop>();
            Active = backdrop;
            backdrop.Build(rt);
            return backdrop;
        }

        void Build(LevelRuntime rt)
        {
            center = rt.Bounds.center;
            anchorX = center.x;
            anchorY = center.y;
            baseCameraSize = rt.Def != null ? Mathf.Max(3f, rt.Def.CameraSize) : 7.4f;

            Sprite gradient = MakeGradient(GradientTop(rt.Def), GradientBottom(rt.Def), 64);
            var back = Util.NewRenderer("Gradient", transform, Sorting.BackdropFar - 10);
            back.sprite = gradient;
            back.drawMode = SpriteDrawMode.Simple;
            back.transform.position = new Vector3(center.x, center.y, 0f);
            back.transform.localScale = new Vector3(rt.Width + 12f, (rt.Height + 8f) / 16f, 1f);
            back.color = new Color(0.9f, 0.9f, 1f, 1f);

            string id = rt.Def != null ? rt.Def.Id : "";
            levelId = id;
            Sprite painted = Art.Get("env/bg_" + id, P.Center);
            if (painted == Art.Missing && id == "arena")
            {
                painted = Art.Get("env/bg_tutorial", P.Center);
            }

            if (painted != Art.Missing)
            {
                hasNeon = true;
                neonArt = Util.NewRenderer("PaintedBackdropNeon", transform, Sorting.BackdropFar);
                neonArt.sprite = painted;
                neonArt.drawMode = SpriteDrawMode.Simple;
                // Фон приглушён на ~20–25%: чуть холоднее и тише, чтобы персонажи и свет читались.
                neonArt.color = new Color(ArtBrightness, ArtBrightness, Mathf.Min(1f, ArtBrightness * 1.04f), 1f);
                neonWidth = Mathf.Max(0.01f, painted.bounds.size.x);
                neonHeight = Mathf.Max(0.01f, painted.bounds.size.y);
                BuildDirectorArena(id);
                BuildArtAtmosphere(rt);
                cam = Camera.main;
                if (cam != null)
                {
                    FitNeonToCamera(cam);
                }
                else
                {
                    FitNeonToSize(rt.Def != null ? rt.Def.CameraSize : 7.4f);
                    neonArt.transform.position = new Vector3(center.x, center.y, 0f);
                }

                return;
            }

            BuildLegacy(rt);
        }

        void FitNeonToSize(float orthoSize)
        {
            float viewH = Mathf.Max(1f, orthoSize) * 2f;
            float viewW = viewH * TargetAspect;
            ApplyNeonLayout(viewW, viewH, center.x, center.y, 0f, 0f);
        }

        void FitNeonToCamera(Camera c)
        {
            if (neonArt == null || c == null)
            {
                return;
            }

            // Берём максимум из текущего и штатного размера камеры: если в кат-сцене/переходе
            // камера временно приблизилась, фон всё равно остаётся расчитанным на полный кадр.
            float viewH = Mathf.Max(1f, Mathf.Max(c.orthographicSize, baseCameraSize)) * 2f;
            float viewW = viewH * Mathf.Max(0.5f, c.aspect);

            // Очень мягкий bounded-параллакс: фон почти следует за камерой, но
            // отстаёт на доли юнита — глубина есть, стыков и повторов нет.
            float dx = Mathf.Clamp((c.transform.position.x - anchorX) * 0.025f, -MaxDriftX, MaxDriftX);
            float dy = Mathf.Clamp((c.transform.position.y - anchorY) * 0.020f, -MaxDriftY, MaxDriftY);
            ApplyNeonLayout(viewW, viewH, c.transform.position.x, c.transform.position.y, dx, dy);
        }

        /// <summary>Раскладывает фон, дымку и передний план под текущий кадр/камеру.</summary>
        void ApplyNeonLayout(float viewW, float viewH, float camX, float camY, float dx, float dy)
        {
            float scale = Mathf.Max(viewW * Overscan / neonWidth, viewH * Overscan / neonHeight);
            neonArt.transform.localScale = new Vector3(scale, scale, 1f);
            neonArt.transform.position = new Vector3(camX - dx, camY + dy, 0f);

            if (arenaArt != null)
            {
                // Та же циклорама/дрейф, что у базового фона; вес кроссфейда — в UpdateDirectorArenaWeight.
                float arenaScale = Mathf.Max(viewW * Overscan / arenaWidth, viewH * Overscan / arenaHeight);
                arenaArt.transform.localScale = new Vector3(arenaScale, arenaScale, 1f);
                arenaArt.transform.position = new Vector3(camX - dx, camY + dy, 0f);
            }

            if (artHaze != null)
            {
                // Лёгкая холодная дымка поверх живописи, но под игровым слоем.
                artHaze.transform.position = new Vector3(camX, camY, 0f);
                artHaze.transform.localScale = new Vector3(viewW * 1.16f / 4f, viewH * 1.16f / 4f, 1f);
            }

            if (foreground != null)
            {
                // Передний план: чуть больше overscan и в 1.20x более сильный сдвиг.
                // Сдвиг ограничен 85% запаса, поэтому края fg никогда не оголяются.
                float fgScale = Mathf.Max(viewW * ForegroundOverscan / foregroundWidth,
                                          viewH * ForegroundOverscan / foregroundHeight);
                foreground.transform.localScale = new Vector3(fgScale, fgScale, 1f);
                float fgW = foregroundWidth * fgScale;
                float fgH = foregroundHeight * fgScale;
                float fgMx = Mathf.Max(0f, (fgW - viewW) * 0.5f);
                float fgMy = Mathf.Max(0f, (fgH - viewH) * 0.5f);
                float fdx = Mathf.Clamp(dx * ForegroundDriftMul, -fgMx * 0.85f, fgMx * 0.85f);
                float fdy = Mathf.Clamp(dy * ForegroundDriftMul, -fgMy * 0.85f, fgMy * 0.85f);
                foreground.transform.position = new Vector3(camX - fdx, camY + fdy, 0f);
            }
        }

        // ------------------------------------------------------------------ W5: арена Истинного Кукловода

        /// <summary>
        /// Готовит опциональный фон финальной арены env/bg_director_arena.png (только Кабинет).
        /// Пока файла нет — arenaArt == null, рисуется обычный bg_cabinet (поведение не меняется).
        /// </summary>
        void BuildDirectorArena(string id)
        {
            if (id != "cabinet")
            {
                return;
            }

            Sprite arena = Art.Get("env/bg_director_arena", P.Center);
            if (arena == Art.Missing)
            {
                arenaArt = null;
                return;
            }

            arenaWidth = Mathf.Max(0.01f, arena.bounds.size.x);
            arenaHeight = Mathf.Max(0.01f, arena.bounds.size.y);
            arenaArt = Util.NewRenderer("DirectorArenaBackdrop", transform, Sorting.BackdropFar + 1);
            arenaArt.sprite = arena;
            arenaArt.drawMode = SpriteDrawMode.Simple;
            arenaArt.color = new Color(ArtBrightness, ArtBrightness, Mathf.Min(1f, ArtBrightness * 1.04f), 0f);
            arenaArt.gameObject.SetActive(false);
        }

        /// <summary>
        /// Кроссфейд bg_cabinet ↔ bg_director_arena по весу LevelAmbience.DirectorWeight.
        /// Вес ведёт LevelAmbience (unscaled time) и плавно возвращает 0 после смерти boss.director.
        /// </summary>
        void UpdateDirectorArenaWeight()
        {
            if (arenaArt == null)
            {
                return;
            }

            float w = 0f;
            if (levelId == "cabinet" && LevelAmbience.Active != null)
            {
                w = Mathf.Clamp01(LevelAmbience.Active.DirectorWeight);
            }

            directorArenaWeight = w;
            bool showArena = w > 0.001f;
            if (arenaArt.gameObject.activeSelf != showArena)
            {
                arenaArt.gameObject.SetActive(showArena);
            }

            arenaArt.color = new Color(ArtBrightness, ArtBrightness, Mathf.Min(1f, ArtBrightness * 1.04f), w);
            if (neonArt != null)
            {
                Color baseColor = neonArt.color;
                baseColor.a = 1f - w;
                neonArt.color = baseColor;
            }
        }

        // ------------------------------------------------------------------ Фаза 2: дымка и передний план

        void BuildArtAtmosphere(LevelRuntime rt)
        {
            // Лёгкая дымка/вуаль поверх живописи: глубина + мягче контраст с персонажами.
            artHaze = Util.NewRenderer("BackdropHaze", transform, Sorting.BackdropFar + 4);
            artHaze.sprite = Art.Solid;
            artHaze.sharedMaterial = UnlitSpriteMaterial();
            artHaze.color = new Color(0.020f, 0.028f, 0.055f, HazeAlpha);

            BuildForeground(rt);
        }

        /// <summary>
        /// Передний план env/fg_&lt;key&gt;.png: 2048×1152 RGBA, края/верх (тёмные силуэты).
        /// Ищем по id уровня (fg_foyer, fg_tutorial, ...), затем по rt.Def.Background
        /// (на случай алиасов hall/backstage), для arena — зеркально bg_tutorial.
        /// </summary>
        void BuildForeground(LevelRuntime rt)
        {
            if (rt == null || rt.Def == null)
            {
                return;
            }

            string id = rt.Def.Id ?? string.Empty;
            string bgKey = rt.Def.Background ?? string.Empty;
            string path = "env/fg_" + id;
            Sprite fg = Art.Get(path, P.Center);
            if (fg == Art.Missing && !string.IsNullOrEmpty(bgKey) && bgKey != id)
            {
                path = "env/fg_" + bgKey;
                fg = Art.Get(path, P.Center);
            }

            if (fg == Art.Missing && id == "arena")
            {
                path = "env/fg_tutorial";
                fg = Art.Get(path, P.Center);
            }

            if (fg == Art.Missing)
            {
                return;
            }

            foreground = Util.NewRenderer("BackdropForeground", transform, ForegroundOrder);
            foreground.sprite = fg;
            foreground.drawMode = SpriteDrawMode.Simple;
            foreground.color = Color.white;
            foreground.sharedMaterial = UnlitSpriteMaterial();
            foregroundWidth = Mathf.Max(0.01f, fg.bounds.size.x);
            foregroundHeight = Mathf.Max(0.01f, fg.bounds.size.y);
            foregroundKey = path;
        }

        static Material UnlitSpriteMaterial()
        {
            if (unlitSpriteMaterial != null)
            {
                return unlitSpriteMaterial;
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

            unlitSpriteMaterial = new Material(shader);
            unlitSpriteMaterial.name = "Puppeteers_BackdropHaze";
            return unlitSpriteMaterial;
        }

        // ------------------------------------------------------------------ Legacy painted fallback
        void BuildLegacy(LevelRuntime rt)
        {
            float w = rt.Width + 12f;
            float h = rt.Height + 8f;

            Sprite painted = Art.Get(PaintedKey(rt.Def), P.Center, 64f);
            if (painted != Art.Missing)
            {
                var sr = Util.NewRenderer("PaintedBackdrop", transform, Sorting.BackdropFar);
                sr.sprite = painted;
                Art.SetTiled(sr, new Vector2(w, h));
                sr.transform.position = new Vector3(center.x, center.y, 0f);
                sr.color = PaintedTint(rt.Def);
                far = sr.transform;
                farBase = far.position;
                mid = null;

                string layerPath = rt.Def.Id == "ice" ? "env/backdrop" : "env/curtain";
                float layerHeight = rt.Def.Id == "ice" ? 9f : 2.4f;
                Color layerColor;
                switch (rt.Def.Id)
                {
                    case "ice":
                        layerColor = new Color(0.46f, 0.64f, 0.92f, 0.20f);
                        break;
                    case "corridor":
                        layerColor = new Color(0.38f, 0.28f, 0.30f, 0.35f);
                        break;
                    case "cabinet":
                        layerColor = new Color(0.56f, 0.30f, 0.32f, 0.32f);
                        break;
                    default:
                        layerColor = new Color(0.5f, 0.45f, 0.5f, 0.25f);
                        break;
                }

                var layer = Art.Tiled(layerPath, transform, new Vector2(w, layerHeight),
                    new Vector3(center.x, rt.Bounds.min.y + layerHeight * 0.5f + 0.6f, 0f),
                    Sorting.BackdropFar + 8, layerColor);
                layer.name = "BackdropLayer";
                mid = layer.transform;
                midBase = mid.position;
            }
            else
            {
                var hall = Art.Tiled("env/backdrop", transform, new Vector2(w, 5f),
                    new Vector3(center.x, rt.Bounds.min.y + rt.Bounds.size.y * 0.58f, 0f),
                    Sorting.BackdropFar, new Color(0.8f, 0.79f, 0.86f, 0.85f));
                far = hall.transform;
                farBase = far.position;

                var lower = Art.Tiled("env/curtain", transform, new Vector2(w, 6f),
                    new Vector3(center.x, rt.Bounds.min.y + 2.5f, 0f),
                    Sorting.BackdropFar + 6, new Color(0.55f, 0.5f, 0.55f, 0.55f));
                mid = lower.transform;
                midBase = mid.position;
            }

            for (int i = 0; i < 5; i++)
            {
                float x = rt.Bounds.min.x + rt.Width * (0.12f + i * 0.19f);
                var glow = Util.NewRenderer("TopLight", transform, Sorting.BackdropMid + 2);
                glow.sprite = Art.Glow;
                glow.transform.position = new Vector3(x, rt.Bounds.max.y - 1.5f, 0f);
                glow.transform.localScale = new Vector3(9f, 9f, 1f);
                Color lightColor = TopLightColor(rt.Def);
                glow.color = new Color(lightColor.r, lightColor.g, lightColor.b, 0.05f + 0.02f * (i % 3));
                glow.sharedMaterial = Art.AdditiveMaterial();
            }
        }

        static string PaintedKey(LevelDef def)
        {
            string id = def != null ? def.Id : "";
            switch (id)
            {
                case "foyer":
                    return "env/painted_foyer";
                case "opera":
                    return "env/painted_opera";
                case "circus":
                    return "env/painted_circus";
                case "trial":
                    return "env/painted_trial";
                case "workshop":
                    return "env/painted_workshop";
                case "ice":
                    return "env/painted_trial";
                case "corridor":
                    return "env/painted_backstage";
                case "cabinet":
                    return "env/painted_foyer";
                default:
                    return "env/painted_backstage";
            }
        }

        static Color PaintedTint(LevelDef def)
        {
            string id = def != null ? def.Id : "";
            switch (id)
            {
                case "ice":
                    return new Color(0.62f, 0.80f, 1f, 1f);
                case "corridor":
                    return new Color(0.76f, 0.64f, 0.54f, 1f);
                case "cabinet":
                    return new Color(1f, 0.80f, 0.50f, 1f);
                default:
                    return new Color(0.96f, 0.93f, 0.99f, 1f);
            }
        }

        static Color GradientTop(LevelDef def)
        {
            string id = def != null ? def.Id : "";
            switch (id)
            {
                case "ice":
                    return new Color(0.07f, 0.12f, 0.22f);
                case "cabinet":
                    return new Color(0.16f, 0.13f, 0.10f);
                default:
                    return Palette.Deep;
            }
        }

        static Color GradientBottom(LevelDef def)
        {
            string id = def != null ? def.Id : "";
            switch (id)
            {
                case "ice":
                    return new Color(0.02f, 0.04f, 0.08f);
                default:
                    return Palette.Ink;
            }
        }

        static Color TopLightColor(LevelDef def)
        {
            string id = def != null ? def.Id : "";
            switch (id)
            {
                case "ice":
                    return new Color(0.66f, 0.82f, 1f);
                case "cabinet":
                    return new Color(1f, 0.84f, 0.55f);
                default:
                    return new Color(1f, 0.78f, 0.5f);
            }
        }

        Sprite MakeGradient(Color top, Color bottom, int size)
        {
            var tex = new Texture2D(4, size, TextureFormat.RGBA32, false);
            var px = new Color32[4 * size];
            for (int y = 0; y < size; y++)
            {
                float t = y / (float)(size - 1);
                Color c = Color.Lerp(bottom, top, t);
                for (int x = 0; x < 4; x++)
                {
                    px[y * 4 + x] = c;
                }
            }

            tex.SetPixels32(px);
            tex.Apply();
            tex.filterMode = FilterMode.Bilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            return Sprite.Create(tex, new Rect(0, 0, 4, size), P.Center, 4f, 0, SpriteMeshType.FullRect);
        }

        void LateUpdate()
        {
            if (hasNeon)
            {
                if (cam == null)
                {
                    cam = Camera.main;
                }

                if (cam != null)
                {
                    FitNeonToCamera(cam);
                    UpdateDirectorArenaWeight();
                }

                return;
            }

            if (far == null)
            {
                return;
            }

            if (cam == null)
            {
                cam = Camera.main;
                if (cam == null)
                {
                    return;
                }
            }

            Vector3 delta = cam.transform.position - center;
            far.position = farBase + new Vector3(delta.x * 0.06f, delta.y * 0.03f, 0f);
            if (mid != null)
            {
                mid.position = midBase + new Vector3(delta.x * 0.12f, delta.y * 0.05f, 0f);
            }
        }

        void OnDestroy()
        {
            if (Active == this)
            {
                Active = null;
            }
        }
    }
}
