using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    public enum Sfx
    {
        Step,
        Jump,
        Land,
        WallJump,
        Dodge,
        Swing,
        HeavySwing,
        HitLight,
        HitHeavy,
        ParrySwing,
        Parry,
        Riposte,
        Hurt,
        Death,
        Heal,
        Lantern,
        Door,
        UiClick,
        Alert,
        EnemyWindup,
        Heartbeat
    }

    /// <summary>
    /// Процедурный звук: все эффекты синтезируются в рантайме, файлов нет.
    /// Достаточно для прототипа, позже заменяется на настоящие сэмплы.
    /// </summary>
    public class GameAudio : MonoBehaviour
    {
        public static GameAudio I { get; private set; }

        const int Rate = 22050;

        readonly Dictionary<Sfx, AudioClip> clips = new Dictionary<Sfx, AudioClip>();
        AudioSource sfxSource;
        AudioSource ambienceSource;
        AudioSource musicA;
        AudioSource musicB;
        AudioSource stingerSource;
        string currentTheme = "";
        bool musicUsingA = true;
        Coroutine musicFade;
        Coroutine duckRoutine;
        float musicDuck = 1f;
        float musicBaseVolume = 0.55f;

        public static string ThemeForLevel(string levelId)
        {
            switch (levelId)
            {
                case "tutorial":
                case "arena":
                    return "theme_tutorial";
                case "foyer":
                    return "theme_foyer";
                case "opera":
                    return "theme_opera";
                case "circus":
                    return "theme_circus";
                case "trial":
                    return "theme_trial";
                case "workshop":
                    return "theme_workshop";
                case "ice":
                    // Новых треков нет: холодный дворцовый зал — существующая тема Оперы.
                    return "theme_opera";
                case "corridor":
                    // Коридор Возвращения — возвращение в мастерскую/закулисье.
                    return "theme_workshop";
                case "cabinet":
                    // Кабинет режиссёра: финальная тема демо (до агра босса).
                    return "theme_act2_finale";
                default:
                    return "theme_foyer";
            }
        }

        public static string ThemeForBoss(string bossId)
        {
            switch (bossId)
            {
                case "boss.usher":
                    return "boss_usher";
                case "boss.richter":
                    return "boss_richter";
                case "boss.bonnie":
                    return "boss_bonnie";
                case "boss.puppeteer":
                    return "boss_puppeteer";
                case "boss.shadow":
                    return "theme_shadow";
                case "boss.black":
                    // Дуэль в Ледовом дворце: тема Хранителя (существующий wav).
                    return "boss_richter";
                case "boss.director":
                    // Истинная форма Кукловода: его же финальная тема, но другой бой.
                    return "boss_puppeteer";
                default:
                    return "boss_usher";
            }
        }

        /// <summary>Тема, которая сейчас играет (для отладки и смоук-тестов).</summary>
        public static string CurrentTheme
        {
            get { return I != null ? I.currentTheme : ""; }
        }

        /// <summary>Есть ли аудиофайл темы в Resources.</summary>
        public static bool HasTheme(string themeId)
        {
            return !string.IsNullOrEmpty(themeId)
                   && Resources.Load<AudioClip>("Audio/Music/" + themeId) != null;
        }

        public static GameAudio Create()
        {
            var go = new GameObject("~Audio");
            var audio = go.AddComponent<GameAudio>();
            return audio;
        }

        void Awake()
        {
            I = this;

            sfxSource = gameObject.AddComponent<AudioSource>();
            sfxSource.playOnAwake = false;
            sfxSource.spatialBlend = 0f;
            sfxSource.volume = 0.85f;

            ambienceSource = gameObject.AddComponent<AudioSource>();
            ambienceSource.playOnAwake = false;
            ambienceSource.loop = true;
            ambienceSource.spatialBlend = 0f;
            ambienceSource.volume = 0.16f;

            // Музыкальные треки (файлы из Resources/Audio/Music, если они есть).
            musicA = gameObject.AddComponent<AudioSource>();
            musicB = gameObject.AddComponent<AudioSource>();
            ConfigureMusicSource(musicA);
            ConfigureMusicSource(musicB);

            stingerSource = gameObject.AddComponent<AudioSource>();
            stingerSource.playOnAwake = false;
            stingerSource.loop = false;
            stingerSource.spatialBlend = 0f;
            stingerSource.volume = 0.85f;

            BuildClips();

            AudioClip amb = MakeAmbience();
            if (amb != null)
            {
                ambienceSource.clip = amb;
                ambienceSource.Play();
            }
        }

        void OnDestroy()
        {
            if (I == this)
            {
                I = null;
            }
        }

        public static void Play(Sfx sfx, float volume)
        {
            if (I == null)
            {
                return;
            }

            AudioClip clip;
            if (!I.clips.TryGetValue(sfx, out clip) || clip == null)
            {
                return;
            }

            I.sfxSource.PlayOneShot(clip, Mathf.Clamp01(volume) * 0.75f);
        }

        public static void Play(Sfx sfx)
        {
            Play(sfx, 0.8f);
        }

        public static void SetAmbience(float volume)
        {
            if (I != null && I.ambienceSource != null)
            {
                I.ambienceSource.volume = Mathf.Clamp01(volume);
            }
        }

        /// <summary>Короткий стингер (победа, секрет) поверх музыки.</summary>
        public static void PlayStinger(string id, float volume = 0.85f)
        {
            if (I == null || I.stingerSource == null || string.IsNullOrEmpty(id))
            {
                return;
            }

            AudioClip clip = Resources.Load<AudioClip>("Audio/Music/" + id);
            if (clip == null)
            {
                return;
            }

            I.stingerSource.PlayOneShot(clip, Mathf.Clamp01(volume));
        }

        /// <summary>Приглушает музыку на время (кат-сцены, пауза) и плавно возвращает.</summary>
        public static void DuckMusic(float factor, float holdSeconds = 0f, float fade = 0.25f)
        {
            if (I == null)
            {
                return;
            }

            if (I.duckRoutine != null)
            {
                I.StopCoroutine(I.duckRoutine);
            }

            I.duckRoutine = I.StartCoroutine(I.DuckRoutine(Mathf.Clamp01(factor), holdSeconds, fade));
        }

        IEnumerator DuckRoutine(float factor, float holdSeconds, float fade)
        {
            float start = musicDuck;
            float t = 0f;
            while (t < fade)
            {
                t += Time.unscaledDeltaTime;
                musicDuck = Mathf.Lerp(start, factor, Mathf.Clamp01(t / Mathf.Max(0.01f, fade)));
                yield return null;
            }

            musicDuck = factor;
            if (holdSeconds > 0f)
            {
                yield return new WaitForSecondsRealtime(holdSeconds);
            }

            t = 0f;
            while (t < fade * 2f)
            {
                t += Time.unscaledDeltaTime;
                musicDuck = Mathf.Lerp(factor, 1f, Mathf.Clamp01(t / Mathf.Max(0.01f, fade * 2f)));
                yield return null;
            }

            musicDuck = 1f;
            duckRoutine = null;
        }

        void Update()
        {
            if (musicA != null && musicA.isPlaying)
            {
                musicA.volume = musicBaseVolume * musicDuck;
            }

            if (musicB != null && musicB.isPlaying)
            {
                musicB.volume = musicBaseVolume * musicDuck;
            }
        }

        void ConfigureMusicSource(AudioSource source)
        {
            source.playOnAwake = false;
            source.loop = true;
            source.spatialBlend = 0f;
            source.volume = 0f;
        }

        /// <summary>Плавно переключает музыкальную тему локации или босса.</summary>
        public static void PlayTheme(string themeId, float fade = 1.2f)
        {
            if (I == null || string.IsNullOrEmpty(themeId) || I.currentTheme == themeId)
            {
                return;
            }

            AudioClip clip = Resources.Load<AudioClip>("Audio/Music/" + themeId);
            if (clip == null)
            {
                // Файла ещё нет — остаётся процедурный эмбиент.
                return;
            }

            I.currentTheme = themeId;
            if (I.musicFade != null)
            {
                I.StopCoroutine(I.musicFade);
            }

            I.musicFade = I.StartCoroutine(I.CrossfadeMusic(clip, Mathf.Max(0.05f, fade)));
        }

        IEnumerator CrossfadeMusic(AudioClip clip, float duration)
        {
            AudioSource from = musicUsingA ? musicA : musicB;
            AudioSource to = musicUsingA ? musicB : musicA;
            musicUsingA = !musicUsingA;

            to.clip = clip;
            to.volume = 0f;
            to.Play();

            float fromStart = from != null ? from.volume : 0f;
            float t = 0f;
            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.Clamp01(t / duration);
                if (from != null)
                {
                    from.volume = Mathf.Lerp(fromStart, 0f, k);
                }

                to.volume = Mathf.Lerp(0f, musicBaseVolume * musicDuck, k);
                yield return null;
            }

            if (from != null)
            {
                from.Stop();
                from.volume = 0f;
            }

            to.volume = musicBaseVolume * musicDuck;
            musicFade = null;
        }

        void BuildClips()
        {
            clips[Sfx.Step] = Clip("step", Step(), 0.5f);
            clips[Sfx.Jump] = Clip("jump", Jump(), 0.7f);
            clips[Sfx.Land] = Clip("land", Land(), 0.8f);
            clips[Sfx.WallJump] = Clip("walljump", WallJump(), 0.8f);
            clips[Sfx.Dodge] = Clip("dodge", Whoosh(0.26f, 0.1f, 0.55f), 0.9f);
            clips[Sfx.Swing] = Clip("swing", Whoosh(0.16f, 0.28f, 0.9f), 0.9f);
            clips[Sfx.HeavySwing] = Clip("heavyswing", Whoosh(0.34f, 0.12f, 0.7f), 1f);
            clips[Sfx.ParrySwing] = Clip("parryswing", Whoosh(0.12f, 0.4f, 1f), 0.7f);
            clips[Sfx.HitLight] = Clip("hitlight", Hit(0.14f, 780f, 0.8f), 1f);
            clips[Sfx.HitHeavy] = Clip("hitheavy", Hit(0.22f, 240f, 1f), 1f);
            clips[Sfx.Parry] = Clip("parry", Parry(), 1f);
            clips[Sfx.Riposte] = Clip("riposte", Riposte(), 1f);
            clips[Sfx.Hurt] = Clip("hurt", Hurt(), 0.9f);
            clips[Sfx.Death] = Clip("death", Death(), 1f);
            clips[Sfx.Heal] = Clip("heal", Chime(392f, 0.9f), 0.8f);
            clips[Sfx.Lantern] = Clip("lantern", Chime(294f, 1.4f), 0.9f);
            clips[Sfx.Door] = Clip("door", Door(), 0.9f);
            clips[Sfx.UiClick] = Clip("click", Click(), 0.6f);
            clips[Sfx.Alert] = Clip("alert", Alert(), 0.7f);
            clips[Sfx.EnemyWindup] = Clip("windup", Whoosh(0.3f, 0.08f, 0.45f), 0.8f);
            clips[Sfx.Heartbeat] = Clip("heartbeat", Heartbeat(), 0.65f);
        }

        /// <summary>Сердцебиение при низком здоровье: два глухих удара с затуханием.</summary>
        float[] Heartbeat()
        {
            int length = (int)(0.6f * Rate);
            var data = new float[length];
            AddThump(data, 0.02f, 0.9f);
            AddThump(data, 0.28f, 0.6f);
            return data;
        }

        void AddThump(float[] data, float start, float gain)
        {
            int offset = (int)(start * Rate);
            int length = (int)(0.2f * Rate);
            for (int i = 0; i < length && offset + i < data.Length; i++)
            {
                float t = i / (float)Rate;
                float env = Mathf.Exp(-t * 26f);
                float sample = Mathf.Sin(2f * Mathf.PI * 52f * t) * env * gain
                               + Mathf.Sin(2f * Mathf.PI * 104f * t) * env * gain * 0.25f;
                data[offset + i] += sample;
            }
        }

        AudioClip Clip(string name, float[] data, float gain)
        {
            if (data == null || data.Length == 0)
            {
                return null;
            }

            Normalize(data, gain);
            AudioClip clip = AudioClip.Create(name, data.Length, 1, Rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        // ------------------------------------------------------------------ DSP
        static float[] Buffer(float seconds)
        {
            return new float[Mathf.Max(16, Mathf.RoundToInt(seconds * Rate))];
        }

        static void Normalize(float[] data, float peak)
        {
            float max = 0.0001f;
            for (int i = 0; i < data.Length; i++)
            {
                float a = Mathf.Abs(data[i]);
                if (a > max)
                {
                    max = a;
                }
            }

            float k = peak / max;
            for (int i = 0; i < data.Length; i++)
            {
                data[i] *= k;
            }
        }

        static float Noise(ref uint state)
        {
            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;
            return (state / 4294967295f) * 2f - 1f;
        }

        static float[] Step()
        {
            var d = Buffer(0.1f);
            uint s = 12345;
            float lp = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float n = Noise(ref s);
                lp += (n - lp) * 0.16f;
                d[i] = lp * Mathf.Pow(1f - t, 3.5f) * 0.8f;
            }

            return d;
        }

        static float[] Jump()
        {
            var d = Buffer(0.2f);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float f = Mathf.Lerp(180f, 420f, t);
                d[i] = Mathf.Sin(2f * Mathf.PI * f * i / Rate) * Mathf.Pow(1f - t, 2.2f) * 0.5f;
            }

            return d;
        }

        static float[] Land()
        {
            var d = Buffer(0.26f);
            uint s = 999;
            float lp = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float f = Mathf.Lerp(120f, 48f, t);
                float tone = Mathf.Sin(2f * Mathf.PI * f * i / Rate);
                float n = Noise(ref s);
                lp += (n - lp) * 0.05f;
                d[i] = (tone * 0.7f + lp * 0.9f) * Mathf.Pow(1f - t, 3f);
            }

            return d;
        }

        static float[] WallJump()
        {
            var d = Buffer(0.22f);
            uint s = 4242;
            float lp = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float n = Noise(ref s);
                lp += (n - lp) * 0.22f;
                float tone = Mathf.Sin(2f * Mathf.PI * Mathf.Lerp(240f, 520f, t) * i / Rate);
                d[i] = (lp * 0.7f + tone * 0.5f) * Mathf.Pow(1f - t, 2.4f);
            }

            return d;
        }

        static float[] Whoosh(float seconds, float cutoff, float brightness)
        {
            var d = Buffer(seconds);
            uint s = 777;
            float lp = 0f;
            float lp2 = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float n = Noise(ref s);
                lp += (n - lp) * cutoff;
                lp2 += (lp - lp2) * cutoff;
                float env = Mathf.Sin(Mathf.PI * Mathf.Pow(t, 0.65f));
                d[i] = (lp - lp2 * 0.6f) * env * brightness;
            }

            return d;
        }

        static float[] Hit(float seconds, float freq, float sharp)
        {
            var d = Buffer(seconds);
            uint s = 31337;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float n = Noise(ref s);
                float tone = Mathf.Sin(2f * Mathf.PI * freq * i / Rate) * 0.7f
                             + Mathf.Sin(2f * Mathf.PI * freq * 2.4f * i / Rate) * 0.3f;
                float env = Mathf.Pow(1f - t, 5f * sharp);
                d[i] = (tone + n * 0.9f * (1f - t)) * env;
            }

            return d;
        }

        static float[] Parry()
        {
            var d = Buffer(0.62f);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float env = Mathf.Pow(1f - t, 4f);
                float a = 1480f + 12f * Mathf.Sin(i * 0.01f);
                float b = 2210f;
                float c = 3170f;
                float v = Mathf.Sin(2f * Mathf.PI * a * i / Rate) * 0.55f
                          + Mathf.Sin(2f * Mathf.PI * b * i / Rate) * 0.3f
                          + Mathf.Sin(2f * Mathf.PI * c * i / Rate) * 0.18f;
                d[i] = v * env;
            }

            return d;
        }

        static float[] Riposte()
        {
            float[] ring = Parry();
            var d = Buffer(0.85f);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float boom = Mathf.Sin(2f * Mathf.PI * Mathf.Lerp(90f, 45f, t) * i / Rate) * Mathf.Pow(1f - t, 2.5f) * 0.9f;
                float ringSample = i < ring.Length ? ring[i] : 0f;
                d[i] = boom + ringSample * 0.8f;
            }

            return d;
        }

        static float[] Hurt()
        {
            var d = Buffer(0.32f);
            uint s = 6060;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float f = Mathf.Lerp(190f, 120f, t);
                float saw = Mathf.Repeat(i * f / Rate, 1f) * 2f - 1f;
                float n = Noise(ref s);
                d[i] = (saw * 0.7f + n * 0.3f) * Mathf.Pow(1f - t, 2f);
            }

            return d;
        }

        static float[] Death()
        {
            var d = Buffer(1.4f);
            uint s = 1212;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float f = Mathf.Lerp(320f, 60f, Mathf.Pow(t, 0.65f));
                float tone = Mathf.Sin(2f * Mathf.PI * f * i / Rate) * 0.6f;
                float trem = 0.7f + 0.3f * Mathf.Sin(2f * Mathf.PI * 6f * i / Rate);
                float n = Noise(ref s) * 0.2f;
                d[i] = (tone * trem + n) * Mathf.Pow(1f - t, 1.6f);
            }

            return d;
        }

        static float[] Chime(float root, float seconds)
        {
            var d = Buffer(seconds);
            float[] partials = { 1f, 2.01f, 2.98f, 4.2f };
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float v = 0f;
                for (int p = 0; p < partials.Length; p++)
                {
                    float env = Mathf.Exp(-t * (3f + p * 2.6f));
                    v += Mathf.Sin(2f * Mathf.PI * root * partials[p] * i / Rate) * env * (0.55f / (p + 1));
                }

                d[i] = v * Mathf.Clamp01(t * 60f);
            }

            return d;
        }

        static float[] Door()
        {
            var d = Buffer(0.8f);
            uint s = 8484;
            float lp = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float n = Noise(ref s);
                lp += (n - lp) * (0.02f + 0.05f * Mathf.Sin(t * 9f));
                float creak = lp * (0.5f + 0.5f * Mathf.Sin(2f * Mathf.PI * 3f * alt(t)));
                d[i] = creak * Mathf.Sin(Mathf.PI * t);
            }

            return d;
        }

        static float alt(float t)
        {
            return t * t;
        }

        static float[] Click()
        {
            var d = Buffer(0.06f);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                d[i] = Mathf.Sin(2f * Mathf.PI * 1200f * i / Rate) * Mathf.Pow(1f - t, 8f);
            }

            return d;
        }

        static float[] Alert()
        {
            var d = Buffer(0.34f);
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float f = t < 0.5f ? 520f : 390f;
                float env = Mathf.Sin(Mathf.PI * (t * 2f % 1f));
                d[i] = Mathf.Sin(2f * Mathf.PI * f * i / Rate) * env * 0.6f;
            }

            return d;
        }

        AudioClip MakeAmbience()
        {
            float seconds = 8f;
            var d = Buffer(seconds);
            uint s = 2024;
            float lp = 0f;
            float windLp = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)d.Length;
                float drone = Mathf.Sin(2f * Mathf.PI * 55f * i / Rate) * 0.35f
                              + Mathf.Sin(2f * Mathf.PI * 82.5f * i / Rate) * 0.2f
                              + Mathf.Sin(2f * Mathf.PI * 110f * i / Rate) * 0.1f;
                float lfo = 0.7f + 0.3f * Mathf.Sin(2f * Mathf.PI * 0.07f * i / Rate);

                float n = Noise(ref s);
                windLp += (n - windLp) * 0.01f;
                lp += (windLp - lp) * 0.004f;

                d[i] = drone * lfo + lp * 2.2f;
            }

            CrossfadeLoop(d, Rate / 2);
            return Clip("ambience", d, 0.55f);
        }

        static void CrossfadeLoop(float[] data, int fadeSamples)
        {
            if (data.Length < fadeSamples * 2)
            {
                return;
            }

            for (int i = 0; i < fadeSamples; i++)
            {
                float k = i / (float)fadeSamples;
                int tail = data.Length - fadeSamples + i;
                float mixed = data[tail] * (1f - k) + data[i] * k;
                data[tail] = mixed;
            }
        }
    }
}
