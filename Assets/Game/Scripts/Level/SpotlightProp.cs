using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Puppeteers
{
    /// <summary>
    /// Интерактивный софит (ГДД): по E переключает свет между тёплым, холодным и выключенным.
    /// Сделан заметным: крупный корпус, пульсирующий ореол, световой конус и парящий индикатор.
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
        SpriteRenderer beam;
        SpriteRenderer indicator;
        Color stateColor = new Color(1f, 0.82f, 0.55f);
        float brightness = 1f;
        float pulse;

        public static SpotlightProp Create(Transform parent, Vector2 floor)
        {
            var go = new GameObject("SpotlightProp");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2f, 2.8f);
            col.offset = new Vector2(0f, 1.4f);

            var spot = go.AddComponent<SpotlightProp>();
            spot.Build();
            return spot;
        }

        void Build()
        {
            var lamp = Util.NewRenderer("Lamp", transform, Sorting.DecorBack + 3);
            lamp.sprite = Art.Get("env/lantern", P.Low);
            lamp.transform.localScale = new Vector3(1.7f, 1.7f, 1f);
            lamp.color = new Color(0.95f, 0.9f, 0.84f);

            beam = Util.NewRenderer("Beam", transform, Sorting.Lighting - 1);
            beam.sprite = Art.Glow;
            beam.transform.localPosition = new Vector3(0f, 3.8f, 0f);
            beam.transform.localScale = new Vector3(2.4f, 7.8f, 1f);
            beam.sharedMaterial = Art.AdditiveMaterial();

            glow = Util.NewRenderer("Glow", transform, Sorting.Lighting);
            glow.sprite = Art.Glow;
            glow.transform.localPosition = new Vector3(0f, 2.2f, 0f);
            glow.transform.localScale = new Vector3(5.2f, 4.2f, 1f);
            glow.sharedMaterial = Art.AdditiveMaterial();

            indicator = Util.NewRenderer("Indicator", transform, Sorting.Lighting + 1);
            indicator.sprite = Art.Get("fx/ring");
            indicator.transform.localPosition = new Vector3(0f, 3.35f, 0f);
            indicator.transform.localScale = new Vector3(0.5f, 0.5f, 1f);
            indicator.sharedMaterial = Art.AdditiveMaterial();

            Light2D created = LightingRig.CreatePoint(transform, new Vector2(0f, 2.4f),
                new Color(1f, 0.82f, 0.55f), 12f, 2.1f);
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
            ShadowSecret.Check();
        }

        void Apply()
        {
            switch (State)
            {
                case 0:
                    stateColor = new Color(1f, 0.82f, 0.55f);
                    brightness = 1f;
                    break;
                case 1:
                    stateColor = new Color(0.55f, 0.72f, 1f);
                    brightness = 0.85f;
                    break;
                default:
                    stateColor = new Color(0.75f, 0.72f, 0.68f);
                    brightness = 0f;
                    break;
            }

            if (light2D != null)
            {
                light2D.color = stateColor;
                light2D.intensity = 2.1f * brightness;
            }
        }

        void Update()
        {
            pulse += Time.deltaTime;
            float breathe = 0.82f + 0.18f * Mathf.Sin(pulse * 2.4f);
            float haloAlpha = brightness > 0.01f ? (0.22f + 0.1f * breathe) * brightness : 0.05f;
            if (glow != null)
            {
                glow.color = stateColor.WithAlpha(haloAlpha);
            }

            if (beam != null)
            {
                beam.color = stateColor.WithAlpha(brightness > 0.01f ? 0.07f + 0.03f * breathe : 0f);
            }

            if (indicator != null)
            {
                float spin = pulse * 55f;
                indicator.transform.localRotation = Quaternion.Euler(0f, 0f, spin);
                float s = 0.42f + 0.1f * Mathf.Sin(pulse * 3.1f);
                indicator.transform.localScale = new Vector3(s, s, 1f);
                indicator.color = stateColor.WithAlpha(brightness > 0.01f ? 0.85f : 0.35f);
            }
        }
    }
}
