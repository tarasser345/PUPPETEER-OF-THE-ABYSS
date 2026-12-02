using System;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Числа врага одного типа (обычный / сильный / босс-заготовка).</summary>
    [Serializable]
    public class EnemyBalance
    {
        public EnemyKind kind = EnemyKind.Grunt;
        public int maxPips = 16;
        public int damage = 3;
        public float moveSpeed = 2.5f;
        public float detectRange = 7f;
        public float attackRange = 1.9f;
        public float windup = 0.46f;
        public float strike = 0.14f;
        public float recover = 0.55f;
        public float cooldown = 1f;
        public float staggerDuration = 1.7f;
        public float knockbackMul = 1f;
        public Vector2 hitboxOffset = new Vector2(0.75f, 1.05f);
        public Vector2 hitboxSize = new Vector2(1.3f, 1.2f);
        public Color tint = new Color(0.66f, 0.62f, 0.64f);
        public float scale = 1f;
        public int souls = 1;
        public bool elite;

        [Header("Вид")]
        public string headSprite = "player/head_staff";
        public string weaponSprite = "player/baton";
        public float headScale = 1f;

        [Header("Костюм")]
        [Tooltip("Пусто — костюм выбирается по виду врага и локации (PuppetCostume.ForEnemy).")]
        public string costumeId = "";

        [Header("Дальний бой и дистанция (уникальные черты локаций)")]
        public bool rangedAttack;
        public float rangedRange = 8f;
        public float projectileSpeed = 12f;
        public int projectileDamage = 2;
        public int projectileCount = 1;
        public float projectileInterval = 0.12f;
        public float keepDistance;

        [Header("Рывок (силач/смотритель)")]
        public bool chargeAttack;
        public float chargeRangeMin = 3f;
        public float chargeRangeMax = 9f;
        public float chargeSpeed = 8f;
        public int chargeDamage = 6;
        public float chargeWallStun = 1f;

        [Header("Бутафор-щитоносец")]
        public bool shield;
        public string shieldSprite = "";
    }
}
