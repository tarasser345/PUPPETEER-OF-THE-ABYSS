using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Точки крепления (pivot) для спрайтов. Единый контракт между артом и кодом.</summary>
    public static class P
    {
        public static readonly Vector2 Center = new Vector2(0.5f, 0.5f);
        public static readonly Vector2 BodyFoot = new Vector2(0.5f, 0f);
        public static readonly Vector2 Head = new Vector2(0.5f, 0f);
        public static readonly Vector2 Torso = new Vector2(0.5f, 0f);
        public static readonly Vector2 Limb = new Vector2(0.5f, 1f);
        public static readonly Vector2 Foot = new Vector2(0.35f, 0.7f);
        public static readonly Vector2 Scarf = new Vector2(0.06f, 0.55f);
        public static readonly Vector2 Blade = new Vector2(0.5f, 0f);
        public static readonly Vector2 Base = new Vector2(0.5f, 0f);
        public static readonly Vector2 Low = new Vector2(0.5f, 0.15f);
    }

    /// <summary>
    /// Доступ к спрайтам из Resources/Art. Если файла нет — возвращает безопасную заглушку,
    /// поэтому игра запускается даже с пустой папкой арта (можно рисовать постепенно).
    /// </summary>
    public static class Art
    {
        public const float Ppu = 256f;

        static readonly Dictionary<string, Sprite> Cache = new Dictionary<string, Sprite>();
        static readonly HashSet<string> TilingPaths = new HashSet<string>
        {
            "env/plank", "env/wall", "env/curtain", "env/backdrop", "env/seats", "env/rope"
        };

        static Sprite missingSprite;
        static Sprite solidSprite;
        static Sprite glowSprite;
        static Material additiveMaterial;
        static Material litMaterial;

        public static Sprite Get(string path)
        {
            return Get(path, P.Center);
        }

        public static Sprite Get(string path, Vector2 pivot)
        {
            return Get(path, pivot, Ppu);
        }

        public static Sprite Get(string path, Vector2 pivot, float ppu)
        {
            string key = path + "|" + pivot.x.ToString("F3") + "|" + pivot.y.ToString("F3") + "|" + ppu.ToString("F1");
            Sprite cached;
            if (Cache.TryGetValue(key, out cached) && cached != null)
            {
                return cached;
            }

            Texture2D tex = Resources.Load<Texture2D>("Art/" + path);
            if (tex == null)
            {
                // Подстраховка: если текстура импортирована строго как Sprite — берём её из спрайта.
                Sprite asSprite = Resources.Load<Sprite>("Art/" + path);
                if (asSprite != null)
                {
                    tex = asSprite.texture;
                }
            }

            if (tex == null)
            {
                Cache[key] = Missing;
                return Missing;
            }

            tex.filterMode = FilterMode.Bilinear;
            if ((TilingPaths.Contains(path) || path.StartsWith("env/painted_") || path.StartsWith("env/tiles/"))
                && tex.wrapMode != TextureWrapMode.Repeat)
            {
                // wrapMode — состояние сэмплера, Apply() не нужен (и упал бы: текстура не readable).
                tex.wrapMode = TextureWrapMode.Repeat;
            }

            Sprite sprite = Sprite.Create(
                tex,
                new Rect(0f, 0f, tex.width, tex.height),
                pivot,
                ppu,
                0,
                SpriteMeshType.FullRect);
            sprite.name = path;
            Cache[key] = sprite;
            return sprite;
        }

        /// <summary>Белая скруглённая заглушка: рисуется цветом SpriteRenderer'а.</summary>
        public static Sprite Missing
        {
            get
            {
                if (missingSprite != null)
                {
                    return missingSprite;
                }

                const int size = 64;
                var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
                tex.name = "missing_sprite";
                var px = new Color32[size * size];
                Vector2 c = new Vector2((size - 1) * 0.5f, (size - 1) * 0.5f);
                for (int y = 0; y < size; y++)
                {
                    for (int x = 0; x < size; x++)
                    {
                        float d = Vector2.Distance(new Vector2(x, y), c);
                        float a = Mathf.Clamp01((size * 0.46f - d) / 2.5f);
                        px[y * size + x] = new Color32(255, 255, 255, (byte)(a * 255f));
                    }
                }

                tex.SetPixels32(px);
                tex.Apply();
                tex.filterMode = FilterMode.Bilinear;
                missingSprite = Sprite.Create(tex, new Rect(0, 0, size, size), P.Center, Ppu, 0, SpriteMeshType.FullRect);
                return missingSprite;
            }
        }

        /// <summary>Сплошной белый квадрат 1x1 — для заливок, полос, пола.</summary>
        public static Sprite Solid
        {
            get
            {
                if (solidSprite != null)
                {
                    return solidSprite;
                }

                var tex = new Texture2D(4, 4, TextureFormat.RGBA32, false);
                var px = new Color32[16];
                for (int i = 0; i < px.Length; i++)
                {
                    px[i] = new Color32(255, 255, 255, 255);
                }

                tex.SetPixels32(px);
                tex.Apply();
                tex.filterMode = FilterMode.Point;
                tex.wrapMode = TextureWrapMode.Clamp;
                solidSprite = Sprite.Create(tex, new Rect(0, 0, 4, 4), P.Center, 1f, 0, SpriteMeshType.FullRect);
                return solidSprite;
            }
        }

        /// <summary>Мягкое радиальное свечение (белое, умножается цветом рендерера).</summary>
        public static Sprite Glow
        {
            get
            {
                if (glowSprite != null)
                {
                    return glowSprite;
                }

                Sprite loaded = Get("fx/glow");
                if (loaded != Missing)
                {
                    glowSprite = loaded;
                    return glowSprite;
                }

                const int size = 128;
                var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
                tex.name = "procedural_glow";
                var px = new Color32[size * size];
                Vector2 c = new Vector2((size - 1) * 0.5f, (size - 1) * 0.5f);
                float r = size * 0.5f;
                for (int y = 0; y < size; y++)
                {
                    for (int x = 0; x < size; x++)
                    {
                        float d = Vector2.Distance(new Vector2(x, y), c) / r;
                        float a = Mathf.Clamp01(1f - d);
                        a = a * a * (3f - 2f * a);
                        px[y * size + x] = new Color32(255, 255, 255, (byte)(a * 255f));
                    }
                }

                tex.SetPixels32(px);
                tex.Apply();
                tex.filterMode = FilterMode.Bilinear;
                glowSprite = Sprite.Create(tex, new Rect(0, 0, size, size), P.Center, Ppu, 0, SpriteMeshType.FullRect);
                return glowSprite;
            }
        }

        /// <summary>Включает у спрайт-рендерера тайловый режим нужного размера (для полов/стен/портьер).</summary>
        public static void SetTiled(SpriteRenderer sr, Vector2 size)
        {
            if (sr == null)
            {
                return;
            }

            sr.drawMode = SpriteDrawMode.Tiled;
            sr.tileMode = SpriteTileMode.Continuous;
            sr.size = size;
        }

        /// <summary>Создаёт новый рендерер заданного размера с тайловым спрайтом.</summary>
        public static SpriteRenderer Tiled(string path, Transform parent, Vector2 size, Vector3 pos, int order, Color tint)
        {
            var sr = Util.NewRenderer(path, parent, order);
            sr.transform.localPosition = pos;
            sr.sprite = Get(path);
            SetTiled(sr, size);
            sr.color = tint;
            return sr;
        }

        public static SpriteRenderer Place(string path, Transform parent, Vector3 pos, int order, Color tint)
        {
            var sr = Util.NewRenderer(path, parent, order);
            sr.transform.localPosition = pos;
            sr.sprite = Get(path);
            sr.color = tint;
            return sr;
        }

        /// <summary>
        /// Основной материал спрайтов для URP 2D: реагирует на Light2D. Если URP-шейдер
        /// недоступен (например, проект открыт на Built-in), возвращает null — рендерер
        /// останется на материале по умолчанию и игра не потемнеет.
        /// </summary>
        public static Material LitMaterial()
        {
            if (litMaterial != null)
            {
                return litMaterial;
            }

            Shader shader = Shader.Find("Universal Render Pipeline/2D/Sprite-Lit-Default");
            if (shader == null)
            {
                return null;
            }

            litMaterial = new Material(shader);
            litMaterial.name = "Puppeteers_SpriteLit";
            return litMaterial;
        }

        /// <summary>Аддитивный материал (для свечения и искр). Не зависит от пайплайна рендера.</summary>
        public static Material AdditiveMaterial()
        {
            if (additiveMaterial != null)
            {
                return additiveMaterial;
            }

            Shader shader = Shader.Find("Sprites/Default");
            if (shader == null)
            {
                shader = Shader.Find("Unlit/Transparent");
            }

            var mat = new Material(shader);
            mat.name = "Puppeteers_Additive";
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.One);
            mat.SetInt("_ZWrite", 0);
            mat.DisableKeyword("_ALPHATEST_ON");
            mat.EnableKeyword("_ALPHABLEND_ON");
            mat.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            mat.renderQueue = 3000;
            additiveMaterial = mat;
            return additiveMaterial;
        }
    }
}
