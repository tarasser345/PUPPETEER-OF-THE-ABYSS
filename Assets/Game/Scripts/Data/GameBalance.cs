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

            // Бутафор-щитоносец: не пробивается в лоб, только парирование/выстрел/удар в спину.
            if (FindEnemy(EnemyKind.Guard) == null)
            {
                enemies.Add(new EnemyBalance
                {
                    kind = EnemyKind.Guard,
                    maxPips = 26,
                    damage = 4,
                    moveSpeed = 1.6f,
                    detectRange = 7.5f,
                    attackRange = 2.1f,
                    windup = 0.75f,
                    strike = 0.18f,
                    recover = 0.7f,
                    cooldown = 1.2f,
                    staggerDuration = 1.6f,
                    knockbackMul = 0.7f,
                    hitboxOffset = new Vector2(0.85f, 1.05f),
                    hitboxSize = new Vector2(1.5f, 1.4f),
                    tint = new Color(0.52f, 0.56f, 0.62f),
                    scale = 1.1f,
                    souls = 4,
                    elite = false,
                    headSprite = "player/head_staff",
                    weaponSprite = "player/baton",
                    headScale = 1f,
                    shield = true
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

            // Второй босс: Рихтер, Хранитель театра (Оперный театр).
            if (FindBoss("boss.richter") == null)
            {
                bosses.Add(new BossBalance
                {
                    id = "boss.richter",
                    nameKey = "boss.richter",
                    maxPips = 70,
                    damage = 8,
                    souls = 30,
                    style = 1,
                    moveSpeed = 2.6f,
                    detectRange = 18f,
                    attackRange = 2.7f,
                    windup = 0.55f,
                    strike = 0.15f,
                    recover = 0.45f,
                    cooldown = 0.8f,
                    knockbackMul = 1f,
                    hitboxOffset = new Vector2(1.2f, 1.1f),
                    hitboxSize = new Vector2(2.4f, 1.9f),
                    poiseMax = 70f,
                    poiseStunDuration = 2.6f,
                    poiseDecayDelay = 2.2f,
                    poiseDecayPerSecond = 5f,
                    lightPoiseDamage = 6f,
                    heavyPoiseDamage = 15f,
                    parryPoiseDamage = 18f,
                    scale = 1.06f,
                    tint = new Color(0.8f, 0.76f, 0.66f),
                    headSprite = "player/head_richter"
                });
            }

            // Третий босс: Омерзительный Бонни (Цирк).
            if (FindBoss("boss.bonnie") == null)
            {
                bosses.Add(new BossBalance
                {
                    id = "boss.bonnie",
                    nameKey = "boss.bonnie",
                    maxPips = 80,
                    damage = 9,
                    souls = 40,
                    style = 2,
                    moveSpeed = 3.0f,
                    detectRange = 20f,
                    attackRange = 2.8f,
                    windup = 0.45f,
                    strike = 0.13f,
                    recover = 0.35f,
                    cooldown = 0.55f,
                    knockbackMul = 1.1f,
                    hitboxOffset = new Vector2(1.2f, 1.0f),
                    hitboxSize = new Vector2(2.5f, 2.0f),
                    poiseMax = 80f,
                    poiseStunDuration = 2.4f,
                    poiseDecayDelay = 2f,
                    poiseDecayPerSecond = 6f,
                    lightPoiseDamage = 5f,
                    heavyPoiseDamage = 14f,
                    parryPoiseDamage = 16f,
                    scale = 0.95f,
                    tint = new Color(0.85f, 0.62f, 0.72f),
                    headSprite = "player/head_bonnie"
                });
            }

            // Секретный босс «Тень за софитами» (появляется, когда погашены все софиты).
            if (FindBoss("boss.shadow") == null)
            {
                bosses.Add(new BossBalance
                {
                    id = "boss.shadow",
                    nameKey = "boss.shadow",
                    maxPips = 45,
                    damage = 7,
                    souls = 25,
                    style = 2,
                    moveSpeed = 2.8f,
                    detectRange = 18f,
                    attackRange = 2.6f,
                    windup = 0.5f,
                    strike = 0.14f,
                    recover = 0.4f,
                    cooldown = 0.65f,
                    knockbackMul = 1f,
                    hitboxOffset = new Vector2(1.2f, 1.05f),
                    hitboxSize = new Vector2(2.4f, 1.9f),
                    poiseMax = 40f,
                    poiseStunDuration = 2.4f,
                    poiseDecayDelay = 2f,
                    poiseDecayPerSecond = 6f,
                    lightPoiseDamage = 6f,
                    heavyPoiseDamage = 15f,
                    parryPoiseDamage = 18f,
                    scale = 1.08f,
                    tint = new Color(0.32f, 0.3f, 0.42f),
                    headSprite = "player/head_boss"
                });
            }

            for (int i = 0; i < bosses.Count; i++)
            {
                BossBalance boss = bosses[i];
                if (boss == null)
                {
                    continue;
                }

                if (string.IsNullOrEmpty(boss.nameKey))
                {
                    boss.nameKey = string.IsNullOrEmpty(boss.id) ? "boss.usher" : boss.id;
                }

                if (string.IsNullOrEmpty(boss.headSprite))
                {
                    boss.headSprite = boss.id == "boss.richter"
                        ? "player/head_richter"
                        : boss.id == "boss.bonnie" ? "player/head_bonnie" : "player/head_boss";
                }

                if (boss.style < 0)
                {
                    boss.style = 0;
                }
            }
        }
    }
}
