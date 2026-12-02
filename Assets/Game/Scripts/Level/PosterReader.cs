using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Точка осмотра афиши на заднем плане: герой подходит к стене под афишей и по E читает её лор.
    /// </summary>
    public class PosterReader : MonoBehaviour, IInteractable
    {
        string titleKey;
        string bodyKey;

        public string PromptKey
        {
            get { return "interact.poster"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static PosterReader Create(Transform parent, Vector2 ground, string id)
        {
            var go = new GameObject("PosterReader_" + id);
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(ground.x, ground.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2.2f, 3f);
            col.offset = new Vector2(0f, 1.5f);

            var reader = go.AddComponent<PosterReader>();
            reader.titleKey = "poster." + id + ".title";
            reader.bodyKey = "poster." + id + ".lore";
            return reader;
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
            panel.Open(titleKey, bodyKey);
            GameAudio.Play(Sfx.Door, 0.35f);
        }
    }
}
