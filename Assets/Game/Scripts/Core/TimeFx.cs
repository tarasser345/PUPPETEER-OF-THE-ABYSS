using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Управление временем: хитстоп (заморозка на удар) и замедление (парирование, смерть).
    /// Работает на unscaled-времени, поэтому не «залипает».
    /// </summary>
    public class TimeFx : MonoBehaviour
    {
        public static TimeFx I { get; private set; }

        /// <summary>Пауза: полностью замораживает время и игнорирует хитстопы.</summary>
        public static bool Suspended;

        float stopEnd;
        float slowEnd;
        float slowScale = 1f;

        void Awake()
        {
            I = this;
        }

        void OnDestroy()
        {
            if (I == this)
            {
                I = null;
            }

            Time.timeScale = 1f;
        }

        /// <summary>Короткая полная остановка кадров — «вес» удара.</summary>
        public static void HitStop(float seconds)
        {
            if (I == null || seconds <= 0f)
            {
                return;
            }

            I.stopEnd = Mathf.Max(I.stopEnd, Time.unscaledTime + seconds);
        }

        public static void Slow(float scale, float seconds)
        {
            if (I == null)
            {
                return;
            }

            I.slowScale = Mathf.Clamp(scale, 0.02f, 1f);
            I.slowEnd = Mathf.Max(I.slowEnd, Time.unscaledTime + seconds);
        }

        void Update()
        {
            if (Suspended)
            {
                Time.timeScale = 0f;
                return;
            }

            float now = Time.unscaledTime;
            float target = 1f;
            if (now < stopEnd)
            {
                target = 0f;
            }
            else if (now < slowEnd)
            {
                target = slowScale;
            }

            if (!Mathf.Approximately(Time.timeScale, target))
            {
                Time.timeScale = target;
            }
        }
    }
}
