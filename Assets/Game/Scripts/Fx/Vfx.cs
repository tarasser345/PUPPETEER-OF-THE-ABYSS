using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Пул лёгких эффектов на спрайтах: пыль, искры, кольца, вспышки, дуги удара, «призраки» рывка.
    /// Без ParticleSystem — предсказуемо и дёшево для прототипа.
    /// </summary>
    public static class Vfx
    {
        static VfxRunner runner;
        static Material additive;
        static bool ready;

        static void Ensure()
        {
            if (ready && runner != null)
            {
                return;
            }

            ready = true;
            var go = new GameObject("~Vfx");
            UnityEngine.Object.DontDestroyOnLoad(go);
            runner = go.AddComponent<VfxRunner>();
            additive = Art.AdditiveMaterial();
        }

        static Material Mat(bool add)
        {
            return add ? additive : null;
        }

        public static void Dust(Vector2 pos, int count, Vector2 direction)
        {
            Ensure();
            for (int i = 0; i < count; i++)
            {
                Vector2 offset = new Vector2(Random.Range(-0.22f, 0.22f), Random.Range(-0.05f, 0.18f));
                Vector2 vel = direction * Random.Range(0.4f, 1.6f) + new Vector2(Random.Range(-0.7f, 0.7f), Random.Range(0.1f, 1.1f));
                runner.Spawn(Art.Get("fx/dust"), pos + offset, vel, Random.Range(0.35f, 0.6f),
                    new Color(0.75f, 0.71f, 0.64f, 0.42f), Random.Range(0.35f, 0.6f), Random.Range(1.0f, 1.6f), false, -1.2f);
            }
        }

        public static void Sparks(Vector2 pos, Vector2 direction, int count, Color color)
        {
            Ensure();
            for (int i = 0; i < count; i++)
            {
                Vector2 spread = new Vector2(Random.Range(-1f, 1f), Random.Range(-0.6f, 1f)).normalized;
                Vector2 dir = (direction.normalized * 0.8f + spread * 0.9f).normalized;
                float speed = Random.Range(3f, 11f);
                Color c = color;
                c.a = 1f;
                runner.Spawn(Art.Get("fx/spark"), pos, dir * speed, Random.Range(0.18f, 0.45f),
                    c, Random.Range(0.12f, 0.28f), 0.02f, true, 14f);
            }
        }

        public static void Ring(Vector2 pos, float scale, Color color)
        {
            Ensure();
            Color c = color;
            c.a = 0.9f;
            runner.Spawn(Art.Get("fx/ring"), pos, Vector2.zero, 0.28f, c, 0.25f, scale, true, 0f);
        }

        public static void Glow(Vector2 pos, float scale, Color color, float life)
        {
            Ensure();
            Color c = color;
            c.a = 0.65f;
            runner.Spawn(Art.Get("fx/glow"), pos, Vector2.zero, life, c, scale, scale * 1.3f, true, 0f);
        }

        public static void Slash(Vector2 pos, float angle, float scale, Color color)
        {
            Ensure();
            Color c = color;
            c.a = 0.95f;
            runner.SpawnRotated(Art.Get("fx/slash"), pos, Vector2.zero, 0.16f, c, scale, scale * 1.15f, angle);
        }

        public static void Ghost(Vector2 pos, float facing)
        {
            Ensure();
            Sprite sprite = Art.Get("player/silhouette", P.Base);
            var sr = Util.NewRenderer("Ghost", runner.transform, Sorting.PlayerFx);
            sr.sprite = sprite;
            sr.transform.position = new Vector3(pos.x, pos.y, 0f);
            sr.transform.localScale = new Vector3(facing, 1f, 1f);
            sr.color = new Color(0.55f, 0.62f, 0.72f, 0.45f);
            runner.Fade(sr, 0.32f);
        }

        public static void Flash(Color color, float alpha)
        {
            Ensure();
            runner.ScreenFlash = new Color(color.r, color.g, color.b, alpha);
        }

        /// <summary>Тёплый лечебный всплеск: кольцо, свечение и поднимающиеся искры.</summary>
        public static void HealBurst(Vector2 pos)
        {
            Ensure();
            Vector2 center = pos + new Vector2(0f, 0.95f);
            Ring(center, 2.6f, new Color(1f, 0.88f, 0.6f));
            Glow(center, 2.8f, new Color(1f, 0.9f, 0.66f), 0.55f);
            for (int i = 0; i < 12; i++)
            {
                Vector2 start = pos + new Vector2(Random.Range(-0.3f, 0.3f), Random.Range(0.2f, 0.9f));
                Vector2 dir = new Vector2(Random.Range(-0.35f, 0.35f), 1f).normalized;
                runner.Spawn(Art.Get("fx/spark"), start, dir * Random.Range(1.4f, 3.6f),
                    Random.Range(0.45f, 0.85f), new Color(1f, 0.92f, 0.7f, 0.95f),
                    Random.Range(0.1f, 0.2f), 0.02f, true, -0.7f);
            }
        }
    }

    /// <summary>Исполнитель эффектов: живёт отдельным объектом и обновляет частицы.</summary>
    public class VfxRunner : MonoBehaviour
    {
        struct Particle
        {
            public SpriteRenderer Renderer;
            public Vector2 Velocity;
            public float Life;
            public float MaxLife;
            public Color Color;
            public float ScaleFrom;
            public float ScaleTo;
            public float Gravity;
            public bool Active;
            public float Angle;
            public float AngleVel;
        }

        readonly List<Particle> particles = new List<Particle>();
        readonly List<SpriteRenderer> fading = new List<SpriteRenderer>();
        readonly List<float> fadingLife = new List<float>();

        public Color ScreenFlash;

        Material additiveMaterial;
        Image flashImage;

        void Awake()
        {
            additiveMaterial = Art.AdditiveMaterial();
            BuildFlashOverlay();
        }

        /// <summary>Вспышка на весь экран — uGUI Image вместо IMGUI.</summary>
        void BuildFlashOverlay()
        {
            var canvasGo = new GameObject("VfxFlash", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 95;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;

            var imageGo = new GameObject("Flash", typeof(RectTransform), typeof(Image));
            imageGo.transform.SetParent(canvasGo.transform, false);
            flashImage = imageGo.GetComponent<Image>();
            flashImage.raycastTarget = false;
            flashImage.color = new Color(1f, 1f, 1f, 0f);
            var rt = flashImage.rectTransform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        void ApplyFlash()
        {
            if (flashImage == null)
            {
                return;
            }

            Color c = ScreenFlash;
            c.a = Mathf.Clamp01(c.a);
            flashImage.color = c;
            bool visible = c.a > 0.001f;
            if (flashImage.gameObject.activeSelf != visible)
            {
                flashImage.gameObject.SetActive(visible);
            }
        }

        public void Spawn(Sprite sprite, Vector2 pos, Vector2 velocity, float life, Color color, float scaleFrom, float scaleTo, bool add, float gravity)
        {
            SpawnRotated(sprite, pos, velocity, life, color, scaleFrom, scaleTo, 0f, add, gravity);
        }

        public void SpawnRotated(Sprite sprite, Vector2 pos, Vector2 velocity, float life, Color color, float scaleFrom, float scaleTo, float angle, bool add = true, float gravity = 0f)
        {
            // Переиспользуем слот неактивной частицы, чтобы список не рос бесконечно.
            int slot = -1;
            for (int i = 0; i < particles.Count; i++)
            {
                if (!particles[i].Active)
                {
                    slot = i;
                    break;
                }
            }

            if (slot < 0 || particles[slot].Renderer == null)
            {
                if (slot >= 0)
                {
                    particles.RemoveAt(slot);
                }

                SpriteRenderer fresh = Util.NewRenderer("p", transform, Sorting.Vfx);
                particles.Add(default(Particle));
                slot = particles.Count - 1;
                particles[slot] = new Particle { Renderer = fresh };
            }

            Particle p = new Particle
            {
                Renderer = particles[slot].Renderer,
                Velocity = velocity,
                Life = life,
                MaxLife = life,
                Color = color,
                ScaleFrom = scaleFrom,
                ScaleTo = scaleTo,
                Gravity = gravity,
                Active = true,
                Angle = angle,
                AngleVel = 0f
            };

            SpriteRenderer sr = p.Renderer;
            sr.sprite = sprite;
            sr.color = color;
            sr.transform.position = new Vector3(pos.x, pos.y, 0f);
            sr.transform.localRotation = Quaternion.Euler(0f, 0f, angle);
            sr.transform.localScale = new Vector3(scaleFrom, scaleFrom, 1f);
            sr.sortingOrder = Sorting.Vfx;
            if (additiveMaterial == null)
            {
                additiveMaterial = Art.AdditiveMaterial();
            }

            sr.sharedMaterial = additiveMaterial;
            sr.enabled = true;

            particles[slot] = p;
        }

        public void Fade(SpriteRenderer sr, float life)
        {
            fading.Add(sr);
            fadingLife.Add(life);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f)
            {
                dt = Time.unscaledDeltaTime;
            }

            Color flash = ScreenFlash;
            if (flash.a > 0f)
            {
                flash.a = Mathf.MoveTowards(flash.a, 0f, Time.unscaledDeltaTime * 2.2f);
                ScreenFlash = flash;
            }

            ApplyFlash();

            for (int i = 0; i < particles.Count; i++)
            {
                Particle p = particles[i];
                if (!p.Active)
                {
                    continue;
                }

                p.Life -= dt;
                if (p.Life <= 0f || p.Renderer == null)
                {
                    p.Active = false;
                    if (p.Renderer != null)
                    {
                        p.Renderer.enabled = false;
                    }

                    particles[i] = p;
                    continue;
                }

                p.Velocity += new Vector2(0f, -p.Gravity * dt);
                p.Velocity *= 1f - Mathf.Clamp01(dt * 1.6f);
                Vector3 pos = p.Renderer.transform.position + (Vector3)(p.Velocity * dt);
                p.Renderer.transform.position = pos;

                float t = 1f - p.Life / p.MaxLife;
                float s = Mathf.Lerp(p.ScaleFrom, p.ScaleTo, t);
                p.Renderer.transform.localScale = new Vector3(s, s, 1f);

                Color c = p.Color;
                c.a = p.Color.a * (1f - t * t);
                p.Renderer.color = c;

                particles[i] = p;
            }

            for (int i = fading.Count - 1; i >= 0; i--)
            {
                SpriteRenderer sr = fading[i];
                float life = fadingLife[i] - dt;
                if (sr == null)
                {
                    fading.RemoveAt(i);
                    fadingLife.RemoveAt(i);
                    continue;
                }

                float a = Mathf.Clamp01(life / 0.32f);
                Color c = sr.color;
                c.a = 0.45f * a;
                sr.color = c;

                if (life <= 0f)
                {
                    Destroy(sr.gameObject);
                    fading.RemoveAt(i);
                    fadingLife.RemoveAt(i);
                }
                else
                {
                    fadingLife[i] = life;
                }
            }
        }

        void OnDestroy()
        {
            // Оверлей живёт вместе с VfxRunner (DontDestroyOnLoad).
        }
    }
}
