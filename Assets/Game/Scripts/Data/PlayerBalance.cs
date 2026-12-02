using System;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Профиль одной атаки. Значения — стартовые, правятся в GameBalance.asset.</summary>
    [Serializable]
    public class AttackBalance
    {
        public float windup = 0.06f;
        public float active = 0.09f;
        public float recovery = 0.17f;
        public float lunge = 5.2f;
        public int damage = 4;
        public Vector2 offset = new Vector2(0.72f, 1.02f);
        public Vector2 size = new Vector2(1.45f, 1.15f);
        public float knockback = 3.2f;
    }

    /// <summary>Числа игрока: движение, бой, здоровье и механики ГДД (выносливость, лечение, дальний бой).</summary>
    [Serializable]
    public class PlayerBalance
    {
        [Header("Движение")]
        public float runSpeed = 6.6f;
        public float groundAccel = 95f;
        public float groundDecel = 120f;
        public float airAccel = 58f;
        public float airDecel = 26f;
        public float gravity = 46f;
        public float fallGravityMul = 1.32f;
        public float maxFall = 24f;
        public float jumpSpeed = 15.2f;
        public float jumpCut = 0.42f;
        public float coyoteTime = 0.1f;
        public float jumpBufferTime = 0.12f;
        public float wallSlideSpeed = 4.2f;
        public float wallJumpX = 10.4f;
        public float wallJumpY = 14.8f;
        public float wallJumpLock = 0.17f;
        public float wallCoyote = 0.12f;

        [Header("Уклонение")]
        public float dodgeDuration = 0.36f;
        public float dodgeSpeed = 15.5f;
        public float dodgeIFrameStart = 0.04f;
        public float dodgeIFrameEnd = 0.26f;
        public float dodgeCooldown = 0.1f;

        [Header("Присед / подкат / атака вниз")]
        public float crouchSpeedMul = 0.45f;
        public float crouchHeight = 1.1f;
        public float slideSpeed = 13f;
        public float slideDuration = 0.5f;
        public float slideStaminaCost = 25f;
        public float downAttackSpeed = 22f;
        public float downAttackDamageMul = 1.3f;

        [Header("Парирование / тяжёлая атака")]
        public float parryDuration = 0.44f;
        public float parryWindowStart = 0.02f;
        public float parryWindowEnd = 0.21f;
        public float parryStunDuration = 1.7f;
        public float parryStunDurationElite = 2.1f;
        public float parryFailLockout = 0.23f;
        public float heavyChargeMax = 0.9f;
        public int heavyChargeBonusDamage = 5;
        public float heavyChargeLungeBonus = 2f;
        public float riposteDamageMultiplier = 2.2f;
        public float riposteKnockbackMultiplier = 1.4f;

        [Header("Здоровье")]
        public int maxHearts = 5;
        public int pipsPerHeart = 4;
        public float invulnAfterHit = 0.85f;
        public float hurtDuration = 0.3f;
        public int hazardDamage = 4;

        [Header("Атаки")]
        public AttackBalance[] lightCombo = new AttackBalance[0];
        public AttackBalance heavy = new AttackBalance();

        [Header("ГДД: выносливость")]
        public float maxStamina = 100f;
        public float staminaRegenPerSecond = 35f;
        public float staminaRegenDelay = 0.45f;
        public float dodgeStaminaCost = 25f;
        public float parryStaminaCost = 15f;

        [Header("ГДД: лечение")]
        public int healCharges = 3;
        public float healCastTime = 0.9f;
        public int healPerUse = 1;

        [Header("ГДД: дальняя атака")]
        public float rangedCastTime = 0.35f;
        public int rangedAmmoMax = 3;
        public int rangedRefillHits = 3;
        public float rangedDamageMultiplier = 4f;

        [Header("ГДД: души")]
        public int soulsGrunt = 1;
        public int soulsElite = 3;
        public int soulsBoss = 20;

        public void EnsureDefaults()
        {
            if (lightCombo == null || lightCombo.Length == 0)
            {
                lightCombo = new[]
                {
                    new AttackBalance
                    {
                        windup = 0.06f, active = 0.09f, recovery = 0.17f, lunge = 5.2f, damage = 4,
                        offset = new Vector2(0.72f, 1.02f), size = new Vector2(1.45f, 1.15f), knockback = 3.2f
                    },
                    new AttackBalance
                    {
                        windup = 0.07f, active = 0.09f, recovery = 0.17f, lunge = 5.6f, damage = 4,
                        offset = new Vector2(0.78f, 1.0f), size = new Vector2(1.6f, 1.1f), knockback = 3.4f
                    },
                    new AttackBalance
                    {
                        windup = 0.12f, active = 0.11f, recovery = 0.27f, lunge = 7.0f, damage = 6,
                        offset = new Vector2(0.86f, 1.0f), size = new Vector2(1.9f, 1.35f), knockback = 5.2f
                    }
                };
            }

            if (heavy == null)
            {
                heavy = new AttackBalance();
            }

            if (heavy.damage <= 0)
            {
                heavy.windup = 0.24f;
                heavy.active = 0.12f;
                heavy.recovery = 0.34f;
                heavy.lunge = 8.5f;
                heavy.damage = 9;
                heavy.offset = new Vector2(0.95f, 1.0f);
                heavy.size = new Vector2(2.2f, 1.5f);
                heavy.knockback = 7.5f;
            }

            // Ассеты баланса, сохранённые до появления новых полей, получают значения по умолчанию.
            if (crouchSpeedMul <= 0f)
            {
                crouchSpeedMul = 0.45f;
            }

            if (crouchHeight <= 0f)
            {
                crouchHeight = 1.1f;
            }

            if (slideSpeed <= 0f)
            {
                slideSpeed = 13f;
            }

            if (slideDuration <= 0f)
            {
                slideDuration = 0.5f;
            }

            if (slideStaminaCost <= 0f)
            {
                slideStaminaCost = 25f;
            }

            if (downAttackSpeed <= 0f)
            {
                downAttackSpeed = 22f;
            }

            if (downAttackDamageMul <= 0f)
            {
                downAttackDamageMul = 1.3f;
            }
        }
    }
}
