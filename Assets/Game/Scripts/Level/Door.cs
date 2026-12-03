using UnityEngine;

namespace Puppeteers
{
    /// <summary>Дверь-портал на следующую сцену.</summary>
    public class Door : MonoBehaviour, IInteractable
    {
        public string NextLevel = "";
        SpriteRenderer portal;
        float pulse;

        public string PromptKey
        {
            get { return IsLocked ? "interact.locked" : "interact.door"; }
        }

        /// <summary>Дверь в Оперный театр открывается после победы над Кристианом.</summary>
        bool IsLocked
        {
            get
            {
                if (NextLevel == "opera")
                {
                    return !GameSession.BossDefeated;
                }

                if (NextLevel == "circus")
                {
                    return !GameSession.RelicMonocle;
                }

                if (NextLevel == "end")
                {
                    return !(GameSession.BonnieDefeated && GameSession.RelicTicket);
                }

                if (NextLevel == "end2")
                {
                    // Финал Акта II открывается только после победы над Кукловодом.
                    return !GameSession.PuppeteerDefeated;
                }

                if (NextLevel == "corridor")
                {
                    // Коридор Возвращения — за дверью Ледового дворца; нужны «Очки».
                    return !(GameSession.BlackDefeated && GameSession.RelicGlasses);
                }

                // Дверь кабинета открыта всегда: её «замок» — сам boss.director.
                return false;
            }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static Door Create(Transform parent, Vector2 position, string nextLevel)
        {
            var go = new GameObject("Door");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(position.x, position.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2f, 3.2f);
            col.offset = new Vector2(0f, 1.6f);

            var door = go.AddComponent<Door>();
            door.NextLevel = nextLevel;
            door.Build();
            return door;
        }

        void Build()
        {
            var frame = Util.NewRenderer("Frame", transform, Sorting.LevelBack + 2);
            frame.sprite = Art.Get("env/door", P.Base);
            frame.transform.localPosition = Vector3.zero;
            frame.transform.localScale = new Vector3(1.35f, 1.35f, 1f); // дверь выше персонажей

            portal = Util.NewRenderer("Portal", transform, Sorting.DecorBack + 8);
            portal.sprite = Art.Glow;
            portal.transform.localPosition = new Vector3(0f, 1.7f, 0f);
            portal.transform.localScale = new Vector3(1.9f, 3.0f, 1f);
            portal.color = new Color(1f, 0.78f, 0.45f, 0.25f);
            portal.sharedMaterial = Art.AdditiveMaterial();
        }

        void Update()
        {
            pulse += Time.deltaTime;
            if (portal != null)
            {
                float a = 0.2f + 0.12f * Mathf.Sin(pulse * 2.1f);
                portal.color = IsLocked
                    ? new Color(0.7f, 0.35f, 0.3f, a * 0.5f)
                    : new Color(1f, 0.78f, 0.45f, a);
            }
        }

        public bool CanInteract(PlayerController player)
        {
            return !IsLocked;
        }

        public void Interact(PlayerController player)
        {
            GameAudio.Play(Sfx.Door, 0.8f);
            GameBootstrap.GoToLevel(NextLevel);
        }
    }
}
