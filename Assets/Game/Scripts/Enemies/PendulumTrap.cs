using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Маятник-лезвие: качается на нити, ранит при касании, но его можно парировать.
    /// Служит тренажёром для тайминга парирования.
    /// </summary>
    public class PendulumTrap : MonoBehaviour, IEnemy
    {
        public float Length = 5.2f;
        public float SwingSpeed = 1.35f;
        public float MaxAngle = 48f;
        public int Damage = 4;
        public float BladeRadius = 0.55f;

        Transform blade;
        SpriteRenderer bladeSprite;
        SpriteRenderer rope;
        float time;
        float cooldown;
        float deflect;

        public bool IsAlive
        {
            get { return true; }
        }

        public bool IsStaggered
        {
            get { return deflect > 0f; }
        }

        public Vector2 Position
        {
            get { return blade != null ? blade.position : transform.position; }
        }

        public static PendulumTrap Create(Transform parent, Vector2 anchor)
        {
            var go = new GameObject("Pendulum");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(anchor.x, anchor.y, 0f);

            var trap = go.AddComponent<PendulumTrap>();
            trap.Build();
            return trap;
        }

        void Build()
        {
            rope = Util.NewRenderer("Rope", transform, Sorting.DecorBack + 2);
            rope.sprite = Art.Get("env/rope");
            rope.drawMode = SpriteDrawMode.Tiled;
            rope.tileMode = SpriteTileMode.Continuous;
            rope.size = new Vector2(0.12f, Length);
            rope.transform.localPosition = new Vector3(0f, -Length * 0.5f, 0f);
            rope.color = new Color(0.55f, 0.5f, 0.45f);

            // Лезвие подвешено так, что его ЦЕНТР совпадает с точкой крепления к канату:
            // это одновременно центр спрайта и точка проверки попадания.
            const float bladeHalf = 0.95f;
            blade = Util.NewChild("Blade", transform, new Vector3(0f, -(Length + bladeHalf), 0f)).transform;
            bladeSprite = Util.NewRenderer("BladeSprite", blade, Sorting.DecorBack + 4);
            bladeSprite.sprite = Art.Get("player/blade", P.Center);
            bladeSprite.transform.localPosition = Vector3.zero;
            bladeSprite.transform.localScale = new Vector3(1.6f, 1.9f, 1f);
            bladeSprite.transform.localRotation = Quaternion.Euler(0f, 0f, 180f);
            bladeSprite.color = new Color(0.8f, 0.78f, 0.72f);
        }

        void Update()
        {
            if (TimeFx.Suspended)
            {
                return;
            }

            float dt = Time.deltaTime;
            time += dt;
            cooldown -= dt;
            deflect = Mathf.MoveTowards(deflect, 0f, dt * 1.4f);

            float angle = Mathf.Sin(time * SwingSpeed) * (MaxAngle + deflect * 30f);
            transform.localRotation = Quaternion.Euler(0f, 0f, angle);

            PlayerController player = Game.Player;
            if (player == null || player.IsDead || cooldown > 0f)
            {
                return;
            }

            Vector2 point = blade.position;
            if (Vector2.Distance(player.transform.position + Vector3.up * 0.9f, point) > BladeRadius + 0.75f)
            {
                return;
            }

            HitInfo hit = HitInfo.Make(Damage, point, (point - (Vector2)player.transform.position).normalized, 7f, HitKind.Enemy);
            hit.Parryable = true;
            bool parried = player.ReceiveAttack(hit, this);
            cooldown = 0.45f;

            if (parried)
            {
                deflect = 1f;
                Vfx.Ring(point, 1.6f, Palette.Candle);
                Vfx.Sparks(point, Vector2.up, 18, Palette.Candle);
            }
        }

        public bool TryTakeHit(HitInfo hit)
        {
            return false;
        }

        public void OnParried(Vector2 point)
        {
            deflect = 1f;
        }
    }
}
