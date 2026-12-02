using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Puppeteers
{
    /// <summary>
    /// Интерактивный софит (ГДД): по E переключает свет между тёплым, холодным и выключенным.
    /// Меняет Light2D и аддитивное свечение — влияет на атмосферу зала.
    /// </summary>
    public class SpotlightProp : MonoBehaviour, IInteractable
    {
        public string PromptKey
        {
            get { return "interact.spotlight"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        /// <summary>0 — тёплый, 1 — холодный, 2 — выключен.</summary>
        public int State { get; private set; }

        public float CurrentIntensity
        {
            get { return light2D != null ? light2D.intensity : 0f; }
        }

        Light2D light2D;
        SpriteRenderer glow;

        public static SpotlightProp Create(Transform parent, Vector2 floor)
        {
            var go = new GameObject("SpotlightProp");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(1.8f, 2.4f);
            col.offset = new Vector2(0f, 1.2f);

            var spot = go.AddComponent<SpotlightProp>();
            spot.Build();
            return spot;
        }

        void Build()
        {
            var lamp = Util.NewRenderer("Lamp", transform, Sorting.DecorBack + 3);
            lamp.sprite = Art.Get("env/lantern", P.Low);
            lamp.color = new Color(0.9f, 0.86f, 0.82f);

            glow = Util.NewRenderer("Glow", transform, Sorting.Lighting);
            glow.sprite = Art.Glow;
            glow.transform.localPosition = new Vector3(0f, 2.1f, 0f);
            glow.transform.localScale = new Vector3(4.6f, 3.2f, 1f);
            glow.sharedMaterial = Art.AdditiveMaterial();

            Light2D created = LightingRig.CreatePoint(transform, new Vector2(0f, 2.2f),
                new Color(1f, 0.82f, 0.55f), 9.5f, 1.6f);
            light2D = created;
            Apply();
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            State = (State + 1) % 3;
            Apply();
            GameAudio.Play(Sfx.Lantern, 0.7f);
        }

        void Apply()
        {
            Color color;
            float intensity;
            switch (State)
            {
                case 0:
                    color = new Color(1f, 0.82f, 0.55f);
                    intensity = 1.6f;
                    break;
                case 1:
                    color = new Color(0.55f, 0.72f, 1f);
                    intensity = 1.25f;
                    break;
                default:
                    color = new Color(0.7f, 0.7f, 0.7f);
                    intensity = 0f;
                    break;
            }

            if (light2D != null)
            {
                light2D.color = color;
                light2D.intensity = intensity;
            }

            if (glow != null)
            {
                glow.color = new Color(color.r, color.g, color.b, intensity <= 0f ? 0f : 0.22f);
            }
        }
    }
}
