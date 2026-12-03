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
                    headSprite = "player/head_brute", weaponSprite = "weapons/strongman_barbell", headScale = 1.05f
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

            // Уникальные враги локаций (P0-бестиарий). Если в ассете их нет — добавляем данные здесь.
            void AddEnemy(EnemyBalance data)
            {
                if (FindEnemy(data.kind) == null)
                {
                    enemies.Add(data);
                }
            }

            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Usher, maxPips = 20, damage = 3, moveSpeed = 2.2f, detectRange = 7.5f,
                attackRange = 2.2f, windup = 0.7f, strike = 0.16f, recover = 0.55f, cooldown = 1.4f,
                staggerDuration = 2f, knockbackMul = 0.9f,
                hitboxOffset = new Vector2(0.8f, 1.05f), hitboxSize = new Vector2(1.5f, 1.2f),
                tint = new Color(0.72f, 0.66f, 0.52f), scale = 1f, souls = 2,
                headSprite = "heads/head_usher", weaponSprite = "weapons/usher_keycane",
                rangedAttack = true, rangedRange = 6f, projectileSpeed = 15f, projectileDamage = 2
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Porter, maxPips = 24, damage = 4, moveSpeed = 1.4f, detectRange = 6.5f,
                attackRange = 2.6f, windup = 0.85f, strike = 0.18f, recover = 0.9f, cooldown = 1.6f,
                staggerDuration = 2.2f, knockbackMul = 1.2f,
                hitboxOffset = new Vector2(0.95f, 1f), hitboxSize = new Vector2(2.2f, 1.5f),
                tint = new Color(0.5f, 0.4f, 0.3f), scale = 1.15f, souls = 2,
                headSprite = "heads/head_porter", weaponSprite = "weapons/porter_suitcase",
                rangedAttack = true, rangedRange = 7.5f, projectileSpeed = 10f, projectileDamage = 5
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Conductor, maxPips = 22, damage = 3, moveSpeed = 1.9f, detectRange = 9.5f,
                attackRange = 2.7f, windup = 0.5f, strike = 0.13f, recover = 0.5f, cooldown = 0.85f,
                staggerDuration = 2.4f, knockbackMul = 0.8f,
                hitboxOffset = new Vector2(0.85f, 1.1f), hitboxSize = new Vector2(1.5f, 1.3f),
                tint = new Color(0.55f, 0.5f, 0.55f), scale = 1.12f, souls = 4, elite = true,
                headSprite = "heads/head_conductor", weaponSprite = "weapons/conductor_baton", keepDistance = 4f
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Violinist, maxPips = 18, damage = 4, moveSpeed = 2.4f, detectRange = 8.5f,
                attackRange = 3.6f, windup = 0.6f, strike = 0.15f, recover = 0.7f, cooldown = 1.1f,
                staggerDuration = 1.7f, knockbackMul = 1f,
                hitboxOffset = new Vector2(1f, 1.1f), hitboxSize = new Vector2(2.4f, 1.2f),
                tint = new Color(0.45f, 0.32f, 0.24f), scale = 0.98f, souls = 2,
                headSprite = "heads/head_violinist", weaponSprite = "weapons/violinist_bow",
                rangedAttack = true, rangedRange = 8f, projectileSpeed = 22f, projectileDamage = 2,
                projectileCount = 3, projectileInterval = 0.12f, keepDistance = 4f
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Juggler, maxPips = 18, damage = 3, moveSpeed = 2.6f, detectRange = 8f,
                attackRange = 2f, windup = 0.55f, strike = 0.12f, recover = 0.6f, cooldown = 1.2f,
                staggerDuration = 2.2f, knockbackMul = 0.9f,
                hitboxOffset = new Vector2(0.75f, 1.05f), hitboxSize = new Vector2(1.4f, 1.5f),
                tint = new Color(0.8f, 0.55f, 0.5f), scale = 1f, souls = 2,
                headSprite = "heads/head_juggler", weaponSprite = "weapons/juggler_pin",
                rangedAttack = true, rangedRange = 8f, projectileSpeed = 12f, projectileDamage = 2,
                projectileCount = 3, projectileInterval = 0.35f, keepDistance = 4f
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Strongman, maxPips = 34, damage = 6, moveSpeed = 1.5f, detectRange = 9f,
                attackRange = 2.6f, windup = 0.9f, strike = 0.18f, recover = 1f, cooldown = 1.7f,
                staggerDuration = 2.3f, knockbackMul = 1.4f,
                hitboxOffset = new Vector2(1.1f, 1.2f), hitboxSize = new Vector2(2.3f, 1.9f),
                tint = new Color(0.62f, 0.45f, 0.35f), scale = 1.3f, souls = 4, elite = true,
                headSprite = "player/head_brute", weaponSprite = "player/baton"
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Clown, maxPips = 16, damage = 3, moveSpeed = 2.4f, detectRange = 7.5f,
                attackRange = 1.9f, windup = 0.6f, strike = 0.15f, recover = 1f, cooldown = 1.1f,
                staggerDuration = 1.8f, knockbackMul = 0.8f,
                hitboxOffset = new Vector2(0.8f, 1f), hitboxSize = new Vector2(1.6f, 1.4f),
                tint = new Color(0.8f, 0.6f, 0.55f), scale = 0.88f, souls = 2,
                headSprite = "heads/head_clown", weaponSprite = "weapons/clown_popper",
                rangedAttack = true, rangedRange = 6f, projectileSpeed = 11f, projectileDamage = 2,
                projectileCount = 3, projectileInterval = 0.1f, keepDistance = 2.5f
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Warden, maxPips = 38, damage = 6, moveSpeed = 1.4f, detectRange = 9f,
                attackRange = 2.3f, windup = 0.7f, strike = 0.18f, recover = 0.9f, cooldown = 1.4f,
                staggerDuration = 2.2f, knockbackMul = 1.2f,
                hitboxOffset = new Vector2(0.9f, 1.1f), hitboxSize = new Vector2(1.7f, 1.5f),
                tint = new Color(0.5f, 0.55f, 0.62f), scale = 1.2f, souls = 8, elite = true,
                headSprite = "heads/head_warden", weaponSprite = "weapons/warden_mace", shield = true, shieldSprite = "weapons/warden_towershield"
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Judge, maxPips = 48, damage = 8, moveSpeed = 1.7f, detectRange = 11f,
                attackRange = 2.6f, windup = 0.85f, strike = 0.2f, recover = 1.1f, cooldown = 1.2f,
                staggerDuration = 2f, knockbackMul = 1f,
                hitboxOffset = new Vector2(1f, 1.1f), hitboxSize = new Vector2(1.9f, 1.8f),
                tint = new Color(0.32f, 0.32f, 0.38f), scale = 1.25f, souls = 12, elite = true,
                headSprite = "heads/head_judge", weaponSprite = "weapons/judge_gavel"
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Trainee, maxPips = 12, damage = 3, moveSpeed = 1.9f, detectRange = 6.5f,
                attackRange = 1.8f, windup = 0.9f, strike = 0.16f, recover = 1.1f, cooldown = 1.6f,
                staggerDuration = 2f, knockbackMul = 0.9f,
                hitboxOffset = new Vector2(0.75f, 1.05f), hitboxSize = new Vector2(1.3f, 1.2f),
                tint = new Color(0.72f, 0.68f, 0.7f), scale = 0.95f, souls = 1,
                headSprite = "heads/head_trainee", weaponSprite = "player/baton"
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Mirror, maxPips = 28, damage = 4, moveSpeed = 2.6f, detectRange = 9f,
                attackRange = 1.9f, windup = 0.4f, strike = 0.14f, recover = 0.4f, cooldown = 1.2f,
                staggerDuration = 2.4f, knockbackMul = 0.8f,
                hitboxOffset = new Vector2(0.8f, 1.05f), hitboxSize = new Vector2(1.5f, 1.2f),
                tint = new Color(0.68f, 0.8f, 0.92f), scale = 1f, souls = 3, elite = true,
                headSprite = "player/head", weaponSprite = "player/blade"
            });
            AddEnemy(new EnemyBalance
            {
                kind = EnemyKind.Chandelier, maxPips = 30, damage = 5, moveSpeed = 2f, detectRange = 8f,
                attackRange = 3.2f, windup = 0.7f, strike = 0.16f, recover = 0.8f, cooldown = 1.3f,
                staggerDuration = 2.1f, knockbackMul = 1.1f,
                hitboxOffset = new Vector2(1f, 1f), hitboxSize = new Vector2(2.2f, 1.6f),
                tint = new Color(0.82f, 0.7f, 0.45f), scale = 1.1f, souls = 4, elite = true,
                headSprite = "heads/head_chandelier", weaponSprite = "weapons/chandelier_chain"
            });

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

            // Босс Акта II: Кукловод/Мастер (заказчик, усталый режиссёр).
            if (FindBoss("boss.puppeteer") == null)
            {
                bosses.Add(new BossBalance
                {
                    id = "boss.puppeteer",
                    nameKey = "boss.puppeteer",
                    maxPips = 90,
                    damage = 10,
                    souls = 60,
                    style = 1,
                    moveSpeed = 2.4f,
                    detectRange = 20f,
                    attackRange = 2.8f,
                    windup = 0.7f,
                    strike = 0.16f,
                    recover = 0.6f,
                    cooldown = 0.9f,
                    knockbackMul = 1f,
                    hitboxOffset = new Vector2(1.2f, 1.1f),
                    hitboxSize = new Vector2(2.4f, 2f),
                    poiseMax = 90f,
                    poiseStunDuration = 2.5f,
                    poiseDecayDelay = 2.2f,
                    poiseDecayPerSecond = 5f,
                    lightPoiseDamage = 6f,
                    heavyPoiseDamage = 16f,
                    parryPoiseDamage = 18f,
                    scale = 1.12f,
                    tint = new Color(0.72f, 0.66f, 0.55f),
                    headSprite = "heads/head_puppeteer"
                });
            }

            // Босс Акта III: Мистер Блэк (Ледовый дворец) — холодный дуэлянт, стиль 2.
            if (FindBoss("boss.black") == null)
            {
                bosses.Add(new BossBalance
                {
                    id = "boss.black",
                    nameKey = "boss.black",
                    maxPips = 70,
                    damage = 9,
                    souls = 45,
                    style = 2,
                    moveSpeed = 2.7f,
                    detectRange = 18f,
                    attackRange = 2.8f,
                    windup = 0.55f,
                    strike = 0.14f,
                    recover = 0.5f,
                    cooldown = 0.85f,
                    knockbackMul = 1.05f,
                    hitboxOffset = new Vector2(1.2f, 1.1f),
                    hitboxSize = new Vector2(2.4f, 1.9f),
                    poiseMax = 70f,
                    poiseStunDuration = 2.6f,
                    poiseDecayDelay = 2.2f,
                    poiseDecayPerSecond = 5f,
                    lightPoiseDamage = 6f,
                    heavyPoiseDamage = 15f,
                    parryPoiseDamage = 18f,
                    scale = 1.1f,
                    tint = new Color(0.55f, 0.64f, 0.84f),
                    headSprite = "heads/head_usher"
                });
            }

            // Финальный босс: «Кукловод · Истинная форма» (Кабинет) — 120 HP, предельная агрессия.
            if (FindBoss("boss.director") == null)
            {
                bosses.Add(new BossBalance
                {
                    id = "boss.director",
                    nameKey = "boss.director",
                    maxPips = 120,
                    damage = 12,
                    souls = 100,
                    style = 2,
                    moveSpeed = 3.0f,
                    detectRange = 22f,
                    attackRange = 2.9f,
                    windup = 0.42f,
                    strike = 0.12f,
                    recover = 0.32f,
                    cooldown = 0.5f,
                    knockbackMul = 1.15f,
                    hitboxOffset = new Vector2(1.3f, 1.1f),
                    hitboxSize = new Vector2(2.6f, 2.1f),
                    poiseMax = 110f,
                    poiseStunDuration = 2.2f,
                    poiseDecayDelay = 1.8f,
                    poiseDecayPerSecond = 7f,
                    lightPoiseDamage = 5f,
                    heavyPoiseDamage = 13f,
                    parryPoiseDamage = 15f,
                    scale = 1.18f,
                    tint = new Color(1f, 0.88f, 0.62f),
                    headSprite = "heads/head_puppeteer",
                    costumeId = PuppetCostume.BossPuppeteer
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
