using UnityEngine;

namespace Puppeteers
{
    public enum HitKind
    {
        Light,
        Heavy,
        Ranged,
        Riposte,
        Enemy,
        Hazard
    }

    /// <summary>Один удар: урон в стежках сердца, точка, направление отбрасывания.</summary>
    public struct HitInfo
    {
        public int Damage;
        public Vector2 Point;
        public Vector2 Direction;
        public float Knockback;
        public float Stun;
        public HitKind Kind;
        public bool Parryable;

        public static HitInfo Make(int damage, Vector2 point, Vector2 direction, float knockback, HitKind kind)
        {
            return new HitInfo
            {
                Damage = damage,
                Point = point,
                Direction = direction.sqrMagnitude > 0.001f ? direction.normalized : Vector2.right,
                Knockback = knockback,
                Stun = 0.2f,
                Kind = kind,
                Parryable = kind == HitKind.Enemy
            };
        }
    }

    /// <summary>Всё, что игрок может ударить.</summary>
    public interface IEnemy
    {
        bool IsAlive { get; }
        bool IsStaggered { get; }
        Vector2 Position { get; }
        bool TryTakeHit(HitInfo hit);
        void OnParried(Vector2 point);
    }

    /// <summary>Всё, с чем можно взаимодействовать по клавише E.</summary>
    public interface IInteractable
    {
        string PromptKey { get; }
        bool CanInteract(PlayerController player);
        void Interact(PlayerController player);
        Vector2 Position { get; }
    }
}
