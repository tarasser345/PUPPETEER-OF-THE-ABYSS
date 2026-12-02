using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Прокачка за души у Кристиана (ГДД). Улучшения покупаются в хабе после победы над боссом,
    /// уровни сохраняются в JSON и сразу влияют на характеристики героя.
    /// </summary>
    public static class Progression
    {
        public sealed class UpgradeDef
        {
            public readonly string NameKey;
            public readonly int MaxLevel;
            public readonly int BaseCost;
            public readonly int CostStep;

            public UpgradeDef(string nameKey, int maxLevel, int baseCost, int costStep)
            {
                NameKey = nameKey;
                MaxLevel = maxLevel;
                BaseCost = baseCost;
                CostStep = costStep;
            }
        }

        public static readonly UpgradeDef[] Upgrades =
        {
            new UpgradeDef("upgrade.melee_damage", 5, 30, 25),
            new UpgradeDef("upgrade.ranged_damage", 5, 30, 25),
            new UpgradeDef("upgrade.ammo", 2, 60, 80),
            new UpgradeDef("upgrade.dodge", 3, 25, 20),
            new UpgradeDef("upgrade.stamina", 3, 25, 20),
            new UpgradeDef("upgrade.heals", 3, 40, 35)
        };

        static readonly int[] levels = new int[Upgrades.Length];

        public static int Count
        {
            get { return Upgrades.Length; }
        }

        public static int Level(int index)
        {
            if (index < 0 || index >= levels.Length)
            {
                return 0;
            }

            return levels[index];
        }

        public static bool IsMaxed(int index)
        {
            return index >= 0 && index < Upgrades.Length && levels[index] >= Upgrades[index].MaxLevel;
        }

        public static int Cost(int index)
        {
            if (index < 0 || index >= Upgrades.Length)
            {
                return int.MaxValue;
            }

            return Upgrades[index].BaseCost + Upgrades[index].CostStep * levels[index];
        }

        public static bool CanBuy(int index)
        {
            return index >= 0 && index < Upgrades.Length
                   && levels[index] < Upgrades[index].MaxLevel
                   && GameSession.Souls >= Cost(index);
        }

        /// <summary>Покупка улучшения: списывает души, повышает уровень и сохраняет прогресс.</summary>
        public static bool TryBuy(int index)
        {
            if (!CanBuy(index))
            {
                return false;
            }

            GameSession.Souls -= Cost(index);
            levels[index]++;
            SaveManager.Save();
            return true;
        }

        public static float MeleeDamageMul
        {
            get { return 1f + 0.10f * levels[0]; }
        }

        public static float RangedDamageMul
        {
            get { return 1f + 0.12f * levels[1]; }
        }

        public static int AmmoBonus
        {
            get { return levels[2]; }
        }

        public static float DodgeDistanceMul
        {
            get { return 1f + 0.07f * levels[3]; }
        }

        public static float StaminaBonus
        {
            get { return 10f * levels[4]; }
        }

        public static int HealBonus
        {
            get { return levels[5]; }
        }

        public static int[] Export()
        {
            return (int[])levels.Clone();
        }

        public static void Import(int[] data)
        {
            for (int i = 0; i < levels.Length; i++)
            {
                levels[i] = data != null && i < data.Length ? Mathf.Max(0, data[i]) : 0;
                levels[i] = Mathf.Min(levels[i], Upgrades[i].MaxLevel);
            }
        }

        public static void Reset()
        {
            for (int i = 0; i < levels.Length; i++)
            {
                levels[i] = 0;
            }
        }
    }
}
