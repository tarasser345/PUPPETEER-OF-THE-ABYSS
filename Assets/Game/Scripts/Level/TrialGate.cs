using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Вход в комнату испытаний в Фойе-хабе. Открывается реликвией Рихтера (монокль),
    /// после прохождения исчезает. Ведёт на уровень trial.
    /// </summary>
    public class TrialGate : MonoBehaviour, IInteractable
    {
        public static TrialGate Current { get; private set; }

        public string PromptKey
        {
            get { return GameSession.RelicMonocle ? "interact.trial" : "interact.locked"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        SpriteRenderer glow;
        float pulse;

        public static TrialGate Create(Transform parent, Vector2 floor)
        {
            var go = new GameObject("TrialGate");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2.1f, 3.2f);
            col.offset = new Vector2(0f, 1.6f);

            var gate = go.AddComponent<TrialGate>();
            gate.Build();
            Current = gate;
            return gate;
        }

        void Build()
        {
            var frame = Util.NewRenderer("Frame", transform, Sorting.LevelBack + 2);
            // W5: тот же резолвер, что у Door: env/door_portal.png при наличии, иначе env/door.png.
            Sprite frameSprite = Door.ResolvePortalSprite();
            frame.sprite = frameSprite;
            frame.transform.localPosition = Vector3.zero;
            frame.transform.localScale = Door.PortalScale(frameSprite, 1.1f, 1.3f);
            frame.color = new Color(0.8f, 0.72f, 0.62f);

            glow = Util.NewRenderer("Glow", transform, Sorting.Lighting);
            glow.sprite = Art.Glow;
            glow.transform.localPosition = new Vector3(0f, 1.6f, 0f);
            glow.transform.localScale = new Vector3(2.2f, 3.2f, 1f);
            glow.sharedMaterial = Art.AdditiveMaterial();

            LightingRig.CreatePoint(transform, new Vector2(0f, 1.8f), new Color(0.6f, 0.8f, 1f), 6f, 0.9f);
        }

        void Update()
        {
            pulse += Time.deltaTime;
            if (glow != null)
            {
                bool open = GameSession.RelicMonocle;
                float a = 0.16f + 0.08f * Mathf.Sin(pulse * 2.3f);
                glow.color = open
                    ? new Color(0.6f, 0.8f, 1f, a)
                    : new Color(0.8f, 0.4f, 0.3f, a * 0.5f);
            }
        }

        public bool CanInteract(PlayerController player)
        {
            return GameSession.RelicMonocle;
        }

        public void Interact(PlayerController player)
        {
            GameAudio.Play(Sfx.Door, 0.8f);
            GameBootstrap.GoToLevel("trial");
        }

        void OnDestroy()
        {
            if (Current == this)
            {
                Current = null;
            }
        }
    }
}
