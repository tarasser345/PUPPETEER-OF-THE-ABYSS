using Cinemachine;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Камера на Cinemachine (ТЗ): виртуальная камера с Transposer следит за целью,
    /// Confiner2D ограничивает обзор границами комнаты, тряска добавляется поверх Brain.
    /// Наружу сохранён прежний API (Target / SetBounds / SetSize / Shake / SnapToTarget),
    /// чтобы геймплейный код не менялся.
    /// </summary>
    [DefaultExecutionOrder(10000)] // выполняется после CinemachineBrain — тряска ложится поверх
    public class CameraRig : MonoBehaviour
    {
        public float OrthoSize = 7.2f;

        Camera cam;
        CinemachineVirtualCamera vcam;
        CinemachineTransposer body;
        CinemachineConfiner2D confiner;
        PolygonCollider2D confineShape;
        SpriteRenderer vignette;
        Transform target;
        float trauma;
        float seed;

        Transform savedTarget;
        float savedSize;
        bool inCutsceneFocus;

        public Camera Camera
        {
            get { return cam; }
        }

        public Transform Target
        {
            get { return target; }
            set
            {
                target = value;
                if (vcam != null)
                {
                    vcam.Follow = value;
                    vcam.PreviousStateIsValid = false;
                }
            }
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

            var brain = go.AddComponent<CinemachineBrain>();
            brain.m_UpdateMethod = CinemachineBrain.UpdateMethod.LateUpdate;
            brain.m_DefaultBlend = new CinemachineBlendDefinition(CinemachineBlendDefinition.Style.Cut, 0f);

            var rig = go.AddComponent<CameraRig>();
            rig.cam = cam;
            rig.seed = Random.Range(0f, 100f);

            // --- Виртуальная камера: слежение через Transposer (предсказуемая 2D-камера).
            var vcamGo = new GameObject("CM_VCam");
            var vcam = vcamGo.AddComponent<CinemachineVirtualCamera>();
            vcam.Priority = 100;

            LensSettings lens = vcam.m_Lens;
            lens.Orthographic = true;
            lens.OrthographicSize = rig.OrthoSize;
            lens.NearClipPlane = 0.1f;
            lens.FarClipPlane = 100f;
            vcam.m_Lens = lens;

            var body = vcam.AddCinemachineComponent<CinemachineTransposer>();
            body.m_BindingMode = CinemachineTransposer.BindingMode.LockToTargetWithWorldUp;
            body.m_FollowOffset = new Vector3(0f, 1.05f, -10f);
            body.m_XDamping = 0.28f;
            body.m_YDamping = 0.28f;
            body.m_ZDamping = 0f;

            // --- Границы комнаты: полигон-прямоугольник, обновляется в SetBounds.
            var shapeGo = new GameObject("CM_Confine");
            shapeGo.layer = Layers.Fx;
            var poly = shapeGo.AddComponent<PolygonCollider2D>();
            poly.isTrigger = true;
            poly.points = new[]
            {
                new Vector2(0f, 0f), new Vector2(40f, 0f), new Vector2(40f, 20f), new Vector2(0f, 20f)
            };

            var confiner = vcamGo.AddComponent<CinemachineConfiner2D>();
            confiner.m_BoundingShape2D = poly;
            confiner.m_Damping = 0.12f;

            rig.vcam = vcam;
            rig.body = body;
            rig.confiner = confiner;
            rig.confineShape = poly;

            var vignette = Util.NewRenderer("Vignette", go.transform, Sorting.Hud - 1);
            vignette.sprite = Art.Get("fx/vignette");
            vignette.transform.localPosition = new Vector3(0f, 0f, 1f);
            vignette.color = new Color(1f, 1f, 1f, 0.75f);
            rig.vignette = vignette;

            return rig;
        }

        public void SetBounds(Bounds b)
        {
            if (confineShape == null)
            {
                return;
            }

            confineShape.points = new[]
            {
                new Vector2(b.min.x, b.min.y),
                new Vector2(b.max.x, b.min.y),
                new Vector2(b.max.x, b.max.y),
                new Vector2(b.min.x, b.max.y)
            };

            if (confiner != null)
            {
                confiner.InvalidateCache();
            }
        }

        public void SetSize(float size)
        {
            OrthoSize = Mathf.Max(3f, size);

            if (vcam != null)
            {
                LensSettings lens = vcam.m_Lens;
                lens.OrthographicSize = OrthoSize;
                vcam.m_Lens = lens;
            }

            if (cam != null)
            {
                cam.orthographicSize = OrthoSize;
            }

            if (confiner != null)
            {
                confiner.InvalidateCache();
            }
        }

        public void Shake(float amount)
        {
            trauma = Mathf.Clamp01(trauma + amount);
        }

        /// <summary>Кат-сцена: перевести камеру на объект (босс) без смены основного API.</summary>
        public void FocusOn(Transform focus, float size)
        {
            if (vcam == null || focus == null)
            {
                return;
            }

            if (!inCutsceneFocus)
            {
                savedTarget = target;
                savedSize = OrthoSize;
                inCutsceneFocus = true;
            }

            vcam.Follow = focus;
            SetSize(size);
            vcam.PreviousStateIsValid = false;
        }

        /// <summary>Вернуть камеру к прежней цели и размеру.</summary>
        public void EndFocus()
        {
            if (!inCutsceneFocus)
            {
                return;
            }

            inCutsceneFocus = false;
            if (vcam != null)
            {
                vcam.Follow = savedTarget;
                vcam.PreviousStateIsValid = false;
            }

            SetSize(savedSize);
        }

        public void SnapToTarget()
        {
            if (target == null)
            {
                return;
            }

            var desired = new Vector3(target.position.x, target.position.y + 1.05f, -10f);
            if (cam != null)
            {
                cam.transform.position = desired;
            }

            if (vcam != null)
            {
                vcam.transform.position = new Vector3(target.position.x, target.position.y, 0f);
                vcam.PreviousStateIsValid = false;
            }
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;

            // Страховка для 2D: Cinemachine иногда оставляет камеру в плоскости z=0
            // (например, когда Follow временно пуст) — тогда sprite-слой не виден.
            if (cam != null && cam.transform.position.z > -1f)
            {
                Vector3 fixedPos = cam.transform.position;
                fixedPos.z = -10f;
                cam.transform.position = fixedPos;
            }

            // Тряска по «травме»: квадратичное затухание, шум Перлина. Добавляется после Brain.
            trauma = Mathf.Max(0f, trauma - dt * 1.9f);
            float shake = trauma * trauma;
            if (shake > 0.0001f && cam != null)
            {
                float t = Time.unscaledTime * 28f;
                float ox = (Mathf.PerlinNoise(seed, t) - 0.5f) * 2f * shake * 0.55f;
                float oy = (Mathf.PerlinNoise(seed + 11f, t) - 0.5f) * 2f * shake * 0.55f;
                cam.transform.position += new Vector3(ox, oy, 0f);
            }

            if (vignette != null && cam != null)
            {
                float halfH = OrthoSize;
                float halfW = halfH * cam.aspect;
                vignette.transform.localScale = new Vector3(halfW + 0.4f, halfH + 0.4f, 1f);
            }
        }
    }
}
