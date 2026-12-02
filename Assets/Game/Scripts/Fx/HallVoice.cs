using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// «Голос из зала» (идея агента): пустой театр комментирует успехи и смерть героя.
    /// Реплики выходят через HUD-попап, чтобы не мешать кат-сценам и субтитрам.
    /// </summary>
    public static class HallVoice
    {
        static int parryStreak;
        static float lastParryTime = -100f;

        /// <summary>Три парирования подряд — зал аплодирует.</summary>
        public static void OnParry()
        {
            float now = Time.unscaledTime;
            if (now - lastParryTime > 3f)
            {
                parryStreak = 0;
            }

            lastParryTime = now;
            parryStreak++;

            if (parryStreak >= 3)
            {
                parryStreak = 0;
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("voice.applause");
                }
            }
        }

        /// <summary>Смерть героя — «на бис!».</summary>
        public static void OnDeath()
        {
            if (Game.Hud != null)
            {
                Game.Hud.Popup("voice.encore");
            }
        }

        public static void Reset()
        {
            parryStreak = 0;
            lastParryTime = -100f;
        }
    }
}
