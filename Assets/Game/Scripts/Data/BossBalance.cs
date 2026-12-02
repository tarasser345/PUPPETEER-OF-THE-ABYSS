using System;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Числа босса: здоровье, атаки, равновесие (ГДД), награда.</summary>
    [Serializable]
    public class BossBalance
    {
        public string id = "boss.usher";
        public string nameKey = "boss.usher";

        [Header("Здоровье и урон")]
        public int maxPips = 60;
        public int damage = 8;
        public int souls = 20;

        [Header("Поведение")]
        public int style;
        public float moveSpeed = 1.9f;
        public float detectRange = 16f;
        public float attackRange = 2.6f;
        public float windup = 0.9f;
        public float strike = 0.18f;
        public float recover = 0.75f;
        public float cooldown = 1.6f;
        public float knockbackMul = 0.8f;
        public Vector2 hitboxOffset = new Vector2(1.15f, 1.1f);
        public Vector2 hitboxSize = new Vector2(2.3f, 1.8f);

        [Header("Вид")]
        public string headSprite = "";
        public string costumeId = "";

        [Header("Равновесие (poise)")]
        public float poiseMax = 60f;
        public float poiseStunDuration = 3f;
        public float poiseDecayDelay = 2.5f;
        public float poiseDecayPerSecond = 4f;
        public float lightPoiseDamage = 7f;
        public float heavyPoiseDamage = 18f;
        public float parryPoiseDamage = 20f;

        [Header("Вид")]
        public float scale = 1.12f;
        public Color tint = new Color(0.72f, 0.7f, 0.62f);
    }
}
