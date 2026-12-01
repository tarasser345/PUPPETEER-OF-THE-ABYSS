using UnityEngine;

namespace Puppeteers
{
    /// <summary>Деревянный тренировочный манекен: не умирает, качается от ударов, показывает счётчик комбо.</summary>
    public class TrainingDummy : MonoBehaviour, IEnemy
    {
        PuppetRig rig;
        Rigidbody2D rb;
        float wobble;
        float wobbleDir = 1f;
        float life = 1f;
        int hits;
        SpriteRenderer[] renderers;

        public bool IsAlive
        {
            get { return true; }
        }

        public bool IsStaggered
        {
            get { return false; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static TrainingDummy Create(Transform parent, Vector2 feet)
        {
            var go = new GameObject("Dummy");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(feet.x, feet.y, 0f);
            go.layer = Layers.Enemy;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(0.7f, 1.9f);
            col.offset = new Vector2(0f, 0.95f);

            var body = go.AddComponent<Rigidbody2D>();
            body.gravityScale = 3.2f;
            body.freezeRotation = true;

            var dummy = go.AddComponent<TrainingDummy>();
            dummy.Build();
            return dummy;
        }

        void Build()
        {
            rb = GetComponent<Rigidbody2D>();
            rig = PuppetRig.Create(transform, Vector3.zero, new Color(0.72f, 0.6f, 0.46f), 1f, true, Sorting.Enemy);
            rig.Facing = -1f;
            renderers = GetComponentsInChildren<SpriteRenderer>(true);

            var post = Util.NewRenderer("Post", transform, Sorting.Enemy - 6);
            post.sprite = Art.Get("env/pillar", P.Base);
            post.transform.localPosition = new Vector3(0f, 0f, 0f);
            post.transform.localScale = new Vector3(0.18f, 0.5f, 1f);
            post.color = new Color(0.55f, 0.45f, 0.36f);

            var sign = Util.NewRenderer("Sign", transform, Sorting.Enemy + 8);
            sign.sprite = Art.Get("ui/frame");
            sign.transform.localPosition = new Vector3(0f, 2.35f, 0f);
            sign.transform.localScale = new Vector3(0.55f, 0.18f, 1f);
            sign.color = new Color(0.85f, 0.78f, 0.62f, 0.9f);
        }

        void Update()
        {
            if (rig == null)
            {
                return;
            }

            wobble = Mathf.MoveTowards(wobble, 0f, Time.deltaTime * 2.2f);
            rig.Action = RigAction.None;
            rig.Grounded = true;
            rig.Facing = -1f;
            transform.localRotation = Quaternion.Euler(0f, 0f, wobble * wobbleDir * 34f);
        }

        public bool TryTakeHit(HitInfo hit)
        {
            hits++;
            wobble = 1f;
            wobbleDir = hit.Direction.x >= 0f ? 1f : -1f;
            rig.Flash(Palette.Porcelain, 0.08f);
            rig.Squash(0.3f);

            if (hits % 3 == 0 && Game.Hud != null)
            {
                Game.Hud.Popup("popup.stagger");
            }

            return true;
        }

        public void OnParried(Vector2 point)
        {
            wobble = 1.2f;
            rig.Flash(Palette.Candle, 0.1f);
        }
    }
}
