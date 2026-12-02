using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Снаряд дальней атаки (ГДД): летит горизонтально через весь экран, исчезает о врага
    /// или поверхность, урон уже посчитан игроком (×4 от лёгкой атаки).
    /// </summary>
    public class Projectile : MonoBehaviour
    {
        const float Speed = 34f;
        const float MaxLife = 2.5f;

        int damage;
        float facing = 1f;
        float life;
        SpriteRenderer sprite;

        public static Projectile Spawn(Vector2 position, float direction, int damage)
        {
            var go = new GameObject("Projectile");
            go.transform.position = new Vector3(position.x, position.y, 0f);

            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Art.Glow;
            sr.color = Palette.Candle;
            sr.sortingOrder = Sorting.PlayerFx;
            sr.sharedMaterial = Art.AdditiveMaterial();

            go.transform.localScale = new Vector3(0.42f, 0.18f, 1f);

            var projectile = go.AddComponent<Projectile>();
            projectile.damage = damage;
            projectile.facing = direction >= 0f ? 1f : -1f;
            projectile.sprite = sr;
            return projectile;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            life += dt;
            if (life >= MaxLife)
            {
                Destroy(gameObject);
                return;
            }

            Vector2 dir = new Vector2(facing, 0f);
            float step = Speed * dt;
            Vector2 pos = transform.position;

            RaycastHit2D[] hits = Physics2D.RaycastAll(pos, dir, step, Layers.EnemyMask | Layers.GroundMask);
            RaycastHit2D nearest = default(RaycastHit2D);
            bool has = false;

            for (int i = 0; i < hits.Length; i++)
            {
                if (hits[i].collider == null)
                {
                    continue;
                }

                if (!has || hits[i].distance < nearest.distance)
                {
                    nearest = hits[i];
                    has = true;
                }
            }

            if (has)
            {
                transform.position = new Vector3(nearest.point.x, nearest.point.y, 0f);
                ResolveHit(nearest);
                return;
            }

            transform.position = new Vector3(pos.x + dir.x * step, pos.y, 0f);
            transform.localRotation = Quaternion.Euler(0f, 0f, life * 40f * facing);
        }

        void ResolveHit(RaycastHit2D hit)
        {
            IEnemy enemy = hit.collider.GetComponentInParent<IEnemy>();
            if (enemy != null && enemy.IsAlive)
            {
                Vector2 point = hit.point;
                HitInfo info = HitInfo.Make(damage, point, new Vector2(facing, 0.1f), 4.5f, HitKind.Ranged);
                if (enemy.TryTakeHit(info))
                {
                    Vfx.Sparks(point, new Vector2(facing, 0.2f), 14, Palette.Candle);
                    Vfx.Ring(point, 0.6f, Palette.Candle);
                    TimeFx.HitStop(0.06f);
                    if (Game.Camera != null)
                    {
                        Game.Camera.Shake(0.25f);
                    }
                }
            }
            else
            {
                Vfx.Sparks(hit.point, new Vector2(-facing, 0.4f), 6, Palette.Amber);
            }

            Destroy(gameObject);
        }
    }
}
