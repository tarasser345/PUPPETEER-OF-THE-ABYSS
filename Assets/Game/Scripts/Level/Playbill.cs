using UnityEngine;

namespace Puppeteers
{
    /// <summary>Программка/записка на уровне (идея агента «программки-лор»). По E открывает LorePanel.</summary>
    public class Playbill : MonoBehaviour, IInteractable
    {
        string titleKey;
        string bodyKey;

        public string PromptKey
        {
            get { return "interact.playbill"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static Playbill Create(Transform parent, Vector2 floor, string titleKey, string bodyKey)
        {
            var go = new GameObject("Playbill");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(1.4f, 2f);
            col.offset = new Vector2(0f, 1f);

            var bill = go.AddComponent<Playbill>();
            bill.titleKey = titleKey;
            bill.bodyKey = bodyKey;
            bill.Build();
            return bill;
        }

        void Build()
        {
            var stand = Util.NewRenderer("Stand", transform, Sorting.LevelBack + 3);
            stand.sprite = Art.Solid;
            stand.transform.localPosition = new Vector3(0f, 0.22f, 0f);
            stand.transform.localScale = new Vector3(0.12f, 0.45f, 1f);
            stand.color = new Color(0.3f, 0.22f, 0.16f);

            var sheet = Util.NewRenderer("Sheet", transform, Sorting.DecorBack + 4);
            sheet.sprite = Art.Solid;
            sheet.transform.localPosition = new Vector3(0f, 1.05f, 0f);
            sheet.transform.localScale = new Vector3(0.45f, 0.62f, 1f);
            sheet.color = new Color(0.82f, 0.76f, 0.62f);

            LightingRig.CreatePoint(transform, new Vector2(0f, 1.2f), new Color(1f, 0.86f, 0.58f), 3.5f, 0.7f);
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
            panel.Open(titleKey, bodyKey);
            GameAudio.Play(Sfx.Door, 0.4f);
        }
    }
}
