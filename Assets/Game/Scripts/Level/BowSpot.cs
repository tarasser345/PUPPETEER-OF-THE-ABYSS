using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// «Поклон» (идея агента): интерактивный памятный знак в хабе. Каждый поклон пустому залу
    /// вызывает аплодисменты, а на пятом — награда душами.
    /// </summary>
    public class BowSpot : MonoBehaviour, IInteractable
    {
        public const int RewardEvery = 5;

        public string PromptKey
        {
            get { return "interact.bow"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        SpriteRenderer glow;
        float pulse;

        public static BowSpot Create(Transform parent, Vector2 floor)
        {
            var go = new GameObject("BowSpot");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2f, 2.8f);
            col.offset = new Vector2(0f, 1.4f);

            var spot = go.AddComponent<BowSpot>();
            spot.Build();
            return spot;
        }

        void Build()
        {
            var plaque = Util.NewRenderer("Plaque", transform, Sorting.LevelBack + 3);
            plaque.sprite = Art.Get("env/pillar", P.Base);
            plaque.transform.localScale = new Vector3(0.45f, 0.75f, 1f);
            plaque.color = new Color(0.85f, 0.78f, 0.62f);

            glow = Util.NewRenderer("Glow", transform, Sorting.Lighting);
            glow.sprite = Art.Glow;
            glow.transform.localPosition = new Vector3(0f, 1.6f, 0f);
            glow.transform.localScale = new Vector3(3.4f, 3f, 1f);
            glow.sharedMaterial = Art.AdditiveMaterial();
            glow.color = new Color(1f, 0.84f, 0.5f, 0.22f);

            LightingRig.CreatePoint(transform, new Vector2(0f, 1.5f), new Color(1f, 0.84f, 0.55f), 5f, 1.1f);
        }

        void Update()
        {
            pulse += Time.deltaTime;
            if (glow != null)
            {
                glow.color = new Color(1f, 0.84f, 0.5f, 0.16f + 0.08f * Mathf.Sin(pulse * 2.2f));
            }
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            GameSession.Bows++;
            Vfx.Ring((Vector2)transform.position + new Vector2(0f, 0.3f), 2.2f, Palette.Candle);
            Vfx.Sparks((Vector2)transform.position + new Vector2(0f, 1.3f), Vector2.up, 14, Palette.Candle);
            GameAudio.Play(Sfx.Parry, 0.5f);

            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.bow");
            }

            if (GameSession.Bows == 1 && Game.Hud != null)
            {
                Game.Hud.ShowSubtitle("kris.react.bow", 1.8f);
            }

            if (GameSession.Bows % 10 == 0)
            {
                // «Второй звонок»: редкое событие зала (И12).
                GameSession.AddSouls(25);
                SaveManager.Save();
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("popup.bell_bow");
                    Game.Hud.SetSouls(GameSession.Souls);
                }

                HallVoice.Bell();
            }

            if (GameSession.Bows % RewardEvery == 0)
            {
                GameSession.AddSouls(50);
                SaveManager.Save();
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("popup.bow_reward");
                    Game.Hud.ShowSubtitle("kris.react.bow5", 2.2f);
                    Game.Hud.SetSouls(GameSession.Souls);
                }
            }
            else
            {
                SaveManager.Save();
            }
        }
    }
}
