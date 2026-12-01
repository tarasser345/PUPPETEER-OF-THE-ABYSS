using UnityEngine;

namespace Puppeteers
{
    /// <summary>Мелкие математические помощники, чтобы не дублировать код по проекту.</summary>
    public static class Util
    {
        public static float Approach(float current, float target, float maxDelta)
        {
            if (current < target)
            {
                return Mathf.Min(current + maxDelta, target);
            }

            return Mathf.Max(current - maxDelta, target);
        }

        public static Vector2 Approach(Vector2 current, Vector2 target, float maxDelta)
        {
            Vector2 delta = target - current;
            float dist = delta.magnitude;
            if (dist <= maxDelta)
            {
                return target;
            }

            return current + delta / dist * maxDelta;
        }

        public static float SmoothDamp(float current, float target, ref float velocity, float smoothTime, float dt)
        {
            smoothTime = Mathf.Max(0.0001f, smoothTime);
            float omega = 2f / smoothTime;
            float x = omega * dt;
            float exp = 1f / (1f + x + 0.48f * x * x + 0.235f * x * x * x);
            float change = current - target;
            float temp = (velocity + omega * change) * dt;
            velocity = (velocity - omega * temp) * exp;
            return target + (change + temp) * exp;
        }

        public static Vector2 SmoothDamp(Vector2 current, Vector2 target, ref Vector2 velocity, float smoothTime, float dt)
        {
            return new Vector2(
                SmoothDamp(current.x, target.x, ref velocity.x, smoothTime, dt),
                SmoothDamp(current.y, target.y, ref velocity.y, smoothTime, dt));
        }

        public static float Sign0(float v)
        {
            if (v > 0.001f) return 1f;
            if (v < -0.001f) return -1f;
            return 0f;
        }

        public static Vector2 Rotate(Vector2 v, float degrees)
        {
            float rad = degrees * Mathf.Deg2Rad;
            float cos = Mathf.Cos(rad);
            float sin = Mathf.Sin(rad);
            return new Vector2(v.x * cos - v.y * sin, v.x * sin + v.y * cos);
        }

        /// <summary>Цвет с изменённой яркостью (для вспышек попадания).</summary>
        public static Color Brightness(Color c, float k)
        {
            return new Color(Mathf.Clamp01(c.r * k), Mathf.Clamp01(c.g * k), Mathf.Clamp01(c.b * k), c.a);
        }

        public static Color Lerp(Color a, Color b, float t)
        {
            return Color.Lerp(a, b, Mathf.Clamp01(t));
        }

        /// <summary>Создаёт спрайт-рендерер с настройками по умолчанию (материал — URP 2D Lite).</summary>
        public static SpriteRenderer NewRenderer(string name, Transform parent, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sortingOrder = order;
            Material lit = Art.LitMaterial();
            if (lit != null)
            {
                sr.sharedMaterial = lit;
            }

            return sr;
        }

        public static GameObject NewChild(string name, Transform parent, Vector3 localPos)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            return go;
        }
    }
}
