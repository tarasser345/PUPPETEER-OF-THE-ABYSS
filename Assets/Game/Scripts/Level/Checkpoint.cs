using UnityEngine;

namespace Puppeteers
{
    /// <summary>Софит-чекпоинт: лечит, запоминает точку возрождения.</summary>
    public class Checkpoint : MonoBehaviour, IInteractable
    {
        public bool Lit { get; private set; }

        SpriteRenderer lamp;
        SpriteRenderer glow;
        float pulse;

        public string PromptKey
        {
            get { return Lit ? "interact.rest" : "interact.lantern"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static Checkpoint Create(Transform parent, Vector2 position)
        {
            var go = new GameObject("Lantern");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(position.x, position.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(1.4f, 2.2f);
            col.offset = new Vector2(0f, 1.1f);

            var cp = go.AddComponent<Checkpoint>();
            cp.Build();
            return cp;
        }

        void Build()
        {
            lamp = Util.NewRenderer("Lamp", transform, Sorting.DecorBack + 5);
            lamp.sprite = Art.Get("env/lantern", P.Low);
            lamp.transform.localPosition = new Vector3(0f, 2.15f, 0f);
            lamp.transform.localScale = new Vector3(1.25f, 1.25f, 1f);
            lamp.color = new Color(0.5f, 0.45f, 0.4f, 0.9f);

            glow = Util.NewRenderer("Glow", transform, Sorting.Lighting);
            glow.sprite = Art.Glow;
            glow.transform.localPosition = new Vector3(0f, 2.1f, 0f);
            glow.transform.localScale = Vector3.one * 4.3f;
            glow.color = new Color(1f, 0.82f, 0.55f, 0.0f);
            glow.sharedMaterial = Art.AdditiveMaterial();

            var light = Util.NewRenderer("Floor", transform, Sorting.LevelBack + 1);
            light.sprite = Art.Glow;
            light.transform.localPosition = new Vector3(0f, 0.06f, 0f);
            light.transform.localScale = new Vector3(5f, 1.4f, 1f);
            light.color = new Color(1f, 0.8f, 0.5f, 0f);
            light.sharedMaterial = Art.AdditiveMaterial();
            floorGlow = light;

            LightingRig.CreatePoint(transform, new Vector2(0f, 2.05f), new Color(1f, 0.88f, 0.62f), 8f, 1.9f);
        }

        SpriteRenderer floorGlow;

        void Update()
        {
            pulse += Time.deltaTime;
            float target = Lit ? 1f : 0.42f;
            float flicker = 0.85f + 0.15f * Mathf.Sin(pulse * 4.3f) * Mathf.Sin(pulse * 1.7f + 1f);
            float a = Mathf.Lerp(glow.color.a, target * 0.5f * flicker, Time.deltaTime * 3f);
            glow.color = new Color(1f, 0.82f, 0.55f, a);

            if (floorGlow != null)
            {
                floorGlow.color = new Color(1f, 0.8f, 0.5f, a * 0.5f);
            }

            if (lamp != null)
            {
                lamp.color = Lit
                    ? Color.Lerp(lamp.color, new Color(1f, 0.92f, 0.8f, 1f), Time.deltaTime * 2.5f)
                    : Color.Lerp(lamp.color, new Color(0.42f, 0.38f, 0.34f, 0.9f), Time.deltaTime * 2.5f);
            }
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            Lit = true;
            GameSession.HealFull();
            GameSession.SetCheckpoint(GameSession.CurrentLevel, new Vector2(transform.position.x, transform.position.y + 0.05f));
            if (player != null)
            {
                player.RestoreResources();
            }

            SaveManager.Save();
            Vfx.Glow(new Vector2(transform.position.x, transform.position.y + 2.1f), 4.5f, Palette.Candle, 0.9f);
            Vfx.Ring(new Vector2(transform.position.x, transform.position.y + 0.2f), 3.5f, Palette.Amber);
            if (player != null)
            {
                Vfx.HealBurst(player.transform.position);
            }

            GameAudio.Play(Sfx.Lantern, 0.9f);

            if (Game.Hud != null)
            {
                Game.Hud.PlayHealFx();
                Game.Hud.Popup("interact.rest");
                Game.Hud.SetPrompt(null);
            }
        }
    }
}
