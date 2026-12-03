using UnityEngine;

namespace Puppeteers
{
    /// <summary>Фон уровня: градиент, задник театра, редкие портьеры и лёгкий параллакс.</summary>
    public class ParallaxBackdrop : MonoBehaviour
    {
        Transform far;
        Transform mid;
        Camera cam;
        Vector3 farBase;
        Vector3 midBase;
        Vector3 center;

        public static ParallaxBackdrop Create(LevelRuntime rt)
        {
            var go = new GameObject("Backdrop");
            go.transform.SetParent(rt.Root, false);
            var backdrop = go.AddComponent<ParallaxBackdrop>();
            backdrop.Build(rt);
            return backdrop;
        }

        void Build(LevelRuntime rt)
        {
            center = rt.Bounds.center;
            float w = rt.Width + 12f;
            float h = rt.Height + 8f;

            Sprite gradient = MakeGradient(GradientTop(rt.Def), GradientBottom(rt.Def), 64);
            var back = Util.NewRenderer("Gradient", transform, Sorting.BackdropFar - 10);
            back.sprite = gradient;
            back.drawMode = SpriteDrawMode.Simple;
            back.transform.position = new Vector3(center.x, center.y, 0f);
            // Спрайт 1 x 16 юнитов — растягиваем только по X.
            back.transform.localScale = new Vector3(w, h / 16f, 1f);
            back.color = new Color(0.9f, 0.9f, 1f, 1f);

            Sprite painted = Art.Get(PaintedKey(rt.Def), P.Center, 64f);
            if (painted != Art.Missing)
            {
                // Финальная живопись: painted-задник локации, бесшовный по горизонтали.
                // Акт III не рисует новых PNG: тот же арт, но с холодным/золотым тинтом.
                var sr = Util.NewRenderer("PaintedBackdrop", transform, Sorting.BackdropFar);
                sr.sprite = painted;
                Art.SetTiled(sr, new Vector2(w, h));
                sr.transform.position = new Vector3(center.x, center.y, 0f);
                sr.color = PaintedTint(rt.Def);
                far = sr.transform;
                farBase = far.position;
                mid = null;

                // Дополнительный слой глубины: у дворца — синие арки-колоннада зала,
                // у коридора/кабинета — низкая портьера-юбка сцены (всё из существующих текстур).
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
                // Дальняя галерея театра: одна полоса арок, тайлится только по горизонтали.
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

            // Пятна света сверху — «софиты, которые ещё горят».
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

        /// <summary>Выбор финальной живописи задника по локации (Акт III переиспользует арт).</summary>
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
                    // Ледовый дворец: холодная палитра «Испытания» (тёмно-синий зал с кольцом).
                    return "env/painted_trial";
                case "corridor":
                    // Коридор Возвращения = закулисье/служебные переходы.
                    return "env/painted_backstage";
                case "cabinet":
                    // Кабинет режиссёра = золотая версия живописи Фойе.
                    return "env/painted_foyer";
                default:
                    return "env/painted_backstage";
            }
        }

        /// <summary>Тинт painted-фона: дворец — холодный, кабинет — золотой.</summary>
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
    }
}
