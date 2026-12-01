using UnityEngine;

namespace Puppeteers
{
    /// <summary>Триггер обучающей подсказки: показывает текст, пока игрок внутри зоны.</summary>
    public class TutorialZone : MonoBehaviour
    {
        public string Key = "tut.move";
        public float Radius = 2.8f;

        bool inside;
        static int activeCount;

        public static TutorialZone Create(Transform parent, Vector2 position, string key)
        {
            var go = new GameObject("Tutorial_" + key);
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(position.x, position.y + 0.4f, 0f);
            var zone = go.AddComponent<TutorialZone>();
            zone.Key = key;
            return zone;
        }

        void Update()
        {
            PlayerController player = Game.Player;
            Hud hud = Game.Hud;
            if (player == null || hud == null)
            {
                return;
            }

            bool now = Vector2.Distance(player.transform.position, transform.position) < Radius;
            if (now && !inside)
            {
                inside = true;
                activeCount++;
                hud.SetHint(L.T(Key));
            }
            else if (!now && inside)
            {
                inside = false;
                activeCount = Mathf.Max(0, activeCount - 1);
                if (activeCount == 0)
                {
                    hud.SetHint(null);
                }
            }
        }

        void OnDisable()
        {
            if (inside)
            {
                inside = false;
                activeCount = Mathf.Max(0, activeCount - 1);
            }

            if (activeCount <= 0 && Game.Hud != null)
            {
                Game.Hud.SetHint(null);
            }
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0.9f, 0.7f, 0.3f, 0.4f);
            Gizmos.DrawWireSphere(transform.position, Radius);
        }
    }
}
