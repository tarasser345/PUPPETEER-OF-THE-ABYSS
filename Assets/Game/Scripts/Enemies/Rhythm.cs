using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Партитура Оперы (И7.2): общий метроном 72 BPM. «Музыкальные» враги бьют в такт,
    /// а парирование дирижёра сбивает ритм — оркестр теряет темп на несколько секунд.
    /// </summary>
    public static class Rhythm
    {
        public const float Bpm = 72f;
        static float brokenUntil;

        public static float BeatDuration
        {
            get { return 60f / Bpm; }
        }

        public static float BeatPhase
        {
            get
            {
                float beat = Time.time / BeatDuration;
                return beat - Mathf.Floor(beat);
            }
        }

        public static bool Broken
        {
            get { return Time.time < brokenUntil; }
        }

        /// <summary>Идёт ли сейчас доля такта (окно в долях бита).</summary>
        public static bool OnBeat(float window = 0.22f)
        {
            float phase = BeatPhase;
            return phase <= window || phase >= 1f - window;
        }

        /// <summary>Сбить такт (парирование дирижёра).</summary>
        public static void Break(float seconds)
        {
            brokenUntil = Mathf.Max(brokenUntil, Time.time + seconds);
        }

        public static void Reset()
        {
            brokenUntil = 0f;
        }
    }
}
