using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Единая таблица баланса проекта. Наследуется от ScriptableObject, чтобы правки шли
    /// в инспекторе без пересборки; ассет лежит в Resources/Data/GameBalance.
    /// </summary>
    [CreateAssetMenu(menuName = "Puppeteers/Game Balance", fileName = "GameBalance")]
    public class GameBalance : ScriptableObject
    {
        public PlayerBalance player = new PlayerBalance();
        public List<EnemyBalance> enemies = new List<EnemyBalance>();
        public List<BossBalance> bosses = new List<BossBalance>();

        public EnemyBalance FindEnemy(EnemyKind kind)
        {
            if (enemies == null)
            {
                return null;
            }

            for (int i = 0; i < enemies.Count; i++)
            {
                if (enemies[i] != null && enemies[i].kind == kind)
                {
                    return enemies[i];
                }
            }

            return null;
        }

        public BossBalance FindBoss(string id)
        {
            if (bosses == null)
            {
                return null;
            }

            for (int i = 0; i < bosses.Count; i++)
            {
                if (bosses[i] != null && bosses[i].id == id)
                {
                    return bosses[i];
                }
            }

            return null;
        }

        public void EnsureDefaults()
        {
            if (player == null)
            {
                player = new PlayerBalance();
            }

            player.EnsureDefaults();

            if (enemies == null)
            {
                enemies = new List<EnemyBalance>();
            }

            if (enemies.Count == 0)
            {
                enemies.Add(new EnemyBalance
                {
                    kind = EnemyKind.Grunt, maxPips = 16, damage = 3, moveSpeed = 2.5f, detectRange = 7f,
                    attackRange = 1.9f, windup = 0.46f, strike = 0.14f, recover = 0.55f, cooldown = 1.0f,
                    staggerDuration = 1.7f, knockbackMul = 1f,
                    hitboxOffset = new Vector2(0.75f, 1.05f), hitboxSize = new Vector2(1.3f, 1.2f),
                    tint = new Color(0.66f, 0.62f, 0.64f), scale = 1f, souls = 1, elite = false
                });
                enemies.Add(new EnemyBalance
                {
                    kind = EnemyKind.Executioner, maxPips = 32, damage = 6, moveSpeed = 1.7f, detectRange = 8.5f,
                    attackRange = 2.5f, windup = 0.8f, strike = 0.18f, recover = 0.9f, cooldown = 1.5f,
                    staggerDuration = 2.1f, knockbackMul = 1.35f,
                    hitboxOffset = new Vector2(1.05f, 1.2f), hitboxSize = new Vector2(1.9f, 1.6f),
                    tint = new Color(0.5f, 0.42f, 0.46f), scale = 1.22f, souls = 3, elite = true,
                    headSprite = "player/head_brute", weaponSprite = "player/baton", headScale = 1.05f
                });
            }

            // Миграция старых сохранённых ассетов: новые поля вида врага могли быть пустыми.
            for (int i = 0; i < enemies.Count; i++)
            {
                EnemyBalance enemy = enemies[i];
                if (enemy == null)
                {
                    continue;
                }

                if (string.IsNullOrEmpty(enemy.headSprite))
                {
                    enemy.headSprite = enemy.kind == EnemyKind.Executioner ? "player/head_brute" : "player/head_staff";
                }

                if (string.IsNullOrEmpty(enemy.weaponSprite))
                {
                    enemy.weaponSprite = "player/baton";
                }

                if (enemy.headScale <= 0f)
                {
                    enemy.headScale = 1f;
                }
            }

            if (bosses == null)
            {
                bosses = new List<BossBalance>();
            }

            if (bosses.Count == 0)
            {
                bosses.Add(new BossBalance());
            }
        }
    }
}
