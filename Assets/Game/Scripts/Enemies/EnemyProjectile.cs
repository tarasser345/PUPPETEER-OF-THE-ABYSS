using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Снаряд врага (кегля жонглёра, «струна» скрипача, ключи швейцара, багаж носильщика).
    /// Летит по прямой, бьёт игрока, парируется как обычная атака, гаснет о стены.
    /// </summary>
    public class EnemyProjectile : MonoBehaviour
    {
        float speed;
        int damage;
        PuppetEnemy owner;
        Vector2 direction;
        float life = 4f;

        public static EnemyProjectile Create(Vector2 position, Vector2 direction, float speed, int damage,
            Color color, PuppetEnemy owner)
        {
            var go = new GameObject("EnemyProjectile");
            go.transform.position = new Vector3(position.x, position.y, 0f);
            go.layer = Layers.Fx;

            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Art.Solid;
            sr.color = color;
            sr.sortingOrder = Sorting.EnemyFx;
            go.transform.localScale = new Vector3(0.22f, 0.12f, 1f);
            go.transform.rotation = Quaternion.Euler(0f, 0f, Mathf.Atan2(direction.y, direction.x) * Mathf.Rad2Deg);

            Vfx.Glow(position, 1.1f, color, 0.18f);

            var projectile = go.AddComponent<EnemyProjectile>();
            projectile.speed = speed;
            projectile.damage = damage;
            projectile.owner = owner;
            projectile.direction = direction.normalized;
            return projectile;
        }

        void Update()
        {
            Vector2 pos = transform.position;
            pos += direction * speed * Time.deltaTime;
            transform.position = pos;
            life -= Time.deltaTime;

            if (life <= 0f)
            {
                Destroy(gameObject);
                return;
            }

            if (Physics2D.OverlapCircle(pos, 0.1f, Layers.StandMask) != null)
            {
                Vfx.Sparks(pos, -direction, 6, new Color(0.8f, 0.7f, 0.5f));
                Destroy(gameObject);
                return;
            }

            PlayerController player = Game.Player;
            if (player != null && !player.IsDead)
            {
                Vector2 playerPos = player.transform.position + Vector3.up * 0.9f;
                if ((playerPos - pos).sqrMagnitude < 0.45f * 0.45f)
                {
                    HitInfo hit = HitInfo.Make(damage, pos, direction, 4f, HitKind.Enemy);
                    hit.Parryable = true;
                    player.ReceiveAttack(hit, owner);
                    Destroy(gameObject);
                }
            }
        }
    }
}
