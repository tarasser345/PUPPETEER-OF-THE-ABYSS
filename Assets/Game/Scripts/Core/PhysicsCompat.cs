using UnityEngine;

namespace Puppeteers
{
    /// <summary>Совместимость API Rigidbody2D между Unity 2022 и Unity 6 (velocity → linearVelocity).</summary>
    public static class PhysicsCompat
    {
        public static void SetVelocity(Rigidbody2D rb, Vector2 v)
        {
#if UNITY_6000_0_OR_NEWER
            rb.linearVelocity = v;
#else
            rb.velocity = v;
#endif
        }

        public static Vector2 GetVelocity(Rigidbody2D rb)
        {
#if UNITY_6000_0_OR_NEWER
            return rb.linearVelocity;
#else
            return rb.velocity;
#endif
        }
    }
}
