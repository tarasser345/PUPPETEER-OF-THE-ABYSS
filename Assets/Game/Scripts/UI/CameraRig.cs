using UnityEngine;

namespace Puppeteers
{
    /// <summary>Камера: плавное следование с упреждением, ограничение по границам уровня, тряска.</summary>
    public class CameraRig : MonoBehaviour
    {
        public Transform Target;
        public float OrthoSize = 7.2f;
        public float SmoothTime = 0.16f;
        public float LookAhead = 0.32f;

        Camera cam;
        SpriteRenderer vignette;
        Vector3 velocity;
        Bounds bounds;
        bool hasBounds;
        float trauma;
        float seed;
        Vector2 lastTargetPos;

        public Camera Camera
        {
            get { return cam; }
        }

        public static CameraRig Create()
        {
            var go = new GameObject("Main Camera");
            go.tag = "MainCamera";

            var cam = go.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = 7.2f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Palette.Ink;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 100f;
            cam.transform.position = new Vector3(0f, 0f, -10f);

            go.AddComponent<AudioListener>();
            var rig = go.AddComponent<CameraRig>();
            rig.cam = cam;
            rig.seed = Random.Range(0f, 100f);

            var vignette = Util.NewRenderer("Vignette", go.transform, Sorting.Hud - 1);
            vignette.sprite = Art.Get("fx/vignette");
            vignette.transform.localPosition = new Vector3(0f, 0f, 1f);
            vignette.color = new Color(1f, 1f, 1f, 0.75f);
            rig.vignette = vignette;

            return rig;
        }

        public void SetBounds(Bounds b)
        {
            bounds = b;
            hasBounds = true;
        }

        public void SetSize(float size)
        {
            OrthoSize = Mathf.Max(3f, size);
            if (cam != null)
            {
                cam.orthographicSize = OrthoSize;
            }
        }

        public void Shake(float amount)
        {
            trauma = Mathf.Clamp01(trauma + amount);
        }

        public void SnapToTarget()
        {
            if (Target == null)
            {
                return;
            }

            transform.position = new Vector3(Target.position.x, Target.position.y + 1f, -10f);
            ClampToBounds();
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (Target == null)
            {
                return;
            }

            Vector2 targetPos = Target.position + Vector3.up * 1.05f;
            Vector2 delta = targetPos - lastTargetPos;
            lastTargetPos = targetPos;

            Vector2 look = Vector2.ClampMagnitude(delta / Mathf.Max(0.0001f, dt) * LookAhead, 2.4f);
            Vector3 desired = new Vector3(targetPos.x + look.x, targetPos.y + look.y * 0.35f, -10f);

            Vector3 pos = Vector3.SmoothDamp(transform.position, desired, ref velocity, SmoothTime, Mathf.Infinity, dt);
            transform.position = new Vector3(pos.x, pos.y, -10f);
            ClampToBounds();

            // Тряска по «травме»: квадратичное затухание, шум Перлина.
            trauma = Mathf.Max(0f, trauma - dt * 1.9f);
            float shake = trauma * trauma;
            if (shake > 0.0001f)
            {
                float t = Time.unscaledTime * 28f;
                float ox = (Mathf.PerlinNoise(seed, t) - 0.5f) * 2f * shake * 0.55f;
                float oy = (Mathf.PerlinNoise(seed + 11f, t) - 0.5f) * 2f * shake * 0.55f;
                transform.position += new Vector3(ox, oy, 0f);
            }

            if (vignette != null)
            {
                float halfH = OrthoSize;
                float halfW = halfH * cam.aspect;
                vignette.transform.localScale = new Vector3(halfW + 0.4f, halfH + 0.4f, 1f);
            }
        }

        void ClampToBounds()
        {
            if (!hasBounds)
            {
                return;
            }

            float halfH = OrthoSize;
            float halfW = halfH * cam.aspect;

            float minX = bounds.min.x + halfW;
            float maxX = bounds.max.x - halfW;
            float minY = bounds.min.y + halfH;
            float maxY = bounds.max.y - halfH;

            float x = transform.position.x;
            float y = transform.position.y;

            x = minX > maxX ? bounds.center.x : Mathf.Clamp(x, minX, maxX);
            y = minY > maxY ? bounds.center.y : Mathf.Clamp(y, minY, maxY);

            transform.position = new Vector3(x, y, -10f);
        }
    }
}
