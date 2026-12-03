using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Puppeteers
{
    /// <summary>
    /// 2D-свет URP (ТЗ): глобальный тёплый свет сцены + точечные источники у софитов,
    /// ламп и пятен света. Работает только когда апдейтятся материалы Sprite-Lit-Default
    /// (см. Util.NewRenderer / Art.LitMaterial).
    /// </summary>
    public class LightingRig : MonoBehaviour
    {
        Light2D global;

        public static LightingRig Create()
        {
            var go = new GameObject("~Lighting");
            var rig = go.AddComponent<LightingRig>();

            var globalGo = new GameObject("GlobalLight");
            globalGo.transform.SetParent(go.transform, false);
            var light = globalGo.AddComponent<Light2D>();
            light.lightType = Light2D.LightType.Global;
            light.color = new Color(1f, 0.94f, 0.86f);
            light.intensity = 0.9f;
            light.blendStyleIndex = 0;
            rig.global = light;

            return rig;
        }

        /// <summary>Тёплый точечный источник — для софитов, ламп и пятен света.</summary>
        public static Light2D CreatePoint(Transform parent, Vector2 position, Color color, float radius, float intensity)
        {
            var go = new GameObject("Light2D_Point");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(position.x, position.y, 0f);

            var light = go.AddComponent<Light2D>();
            light.lightType = Light2D.LightType.Point;
            light.color = color;
            light.intensity = intensity;
            light.blendStyleIndex = 0;
            light.pointLightInnerRadius = Mathf.Max(0.2f, radius * 0.2f);
            light.pointLightOuterRadius = radius;
            light.shadowsEnabled = false;
            light.volumetricEnabled = false;
            return light;
        }

        public void SetAmbient(float intensity)
        {
            if (global != null)
            {
                global.intensity = intensity;
            }
        }

        /// <summary>
        /// Настроение локации без новых ассетов: цвет и сила глобального 2D-света.
        /// Акт III делает лёд холодно-синим, закулисье — тёплым сумраком, кабинет — золотом.
        /// </summary>
        public void ApplyLevelMood(string levelId)
        {
            if (global == null)
            {
                return;
            }

            switch (levelId)
            {
                case "ice":
                    global.color = new Color(0.66f, 0.78f, 1f);
                    global.intensity = 0.82f;
                    break;
                case "corridor":
                    global.color = new Color(1f, 0.90f, 0.80f);
                    global.intensity = 0.72f;
                    break;
                case "cabinet":
                    global.color = new Color(1f, 0.90f, 0.74f);
                    global.intensity = 0.95f;
                    break;
                default:
                    global.color = new Color(1f, 0.94f, 0.86f);
                    global.intensity = 0.9f;
                    break;
            }
        }
    }
}
