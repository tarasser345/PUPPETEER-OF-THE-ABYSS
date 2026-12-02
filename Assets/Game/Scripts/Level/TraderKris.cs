using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Кристиан после победы: сидит за стойкой регистрации в Фойе, говорит и торгует.
    /// Появляется только если босс повержен (флаг в сохранении).
    /// </summary>
    public class TraderKris : MonoBehaviour, IInteractable
    {
        public static TraderKris Current { get; private set; }

        public string PromptKey
        {
            get { return "interact.talk"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static TraderKris Create(Transform parent, Vector2 floor)
        {
            var go = new GameObject("Trader_Kris");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2.2f, 2.6f);
            col.offset = new Vector2(0f, 1.3f);

            var trader = go.AddComponent<TraderKris>();
            trader.Build();
            Current = trader;
            return trader;
        }

        void Build()
        {
            var sr = Util.NewRenderer("Sprite", transform, Sorting.Enemy);
            sr.sprite = Art.Get("npc/christian_sitting", P.Base);
            sr.color = new Color(0.98f, 0.95f, 0.92f);
            sr.transform.localPosition = Vector3.zero;

            LightingRig.CreatePoint(transform, new Vector2(0f, 1.6f), new Color(1f, 0.86f, 0.6f), 5.5f, 1.2f);
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            ShopUI shop = ShopUI.Instance != null ? ShopUI.Instance : ShopUI.Create();
            shop.Open();
            GameAudio.Play(Sfx.Door, 0.5f);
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
