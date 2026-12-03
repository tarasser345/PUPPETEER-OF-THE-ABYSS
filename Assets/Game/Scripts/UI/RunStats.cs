using System.Collections.Generic;
using System.Globalization;
using System.Reflection;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Статистика текущего забега для экрана «Архив зала»: время забега, падения по локациям
    /// и счётчики побед. Собирается без правок боевого кода: водитель раз в кадр опрашивает
    /// <see cref="GameSession"/> и <see cref="TimeFx"/>, поэтому не мешает сейвам и не требует
    /// новых полей в <c>SaveData</c>.
    /// <para>
    /// Другие системы могут обогащать статистику через <see cref="NotifyKill(string)"/>.
    /// Флаги, которые добавляют другие агенты (Акт III: <c>BlackDefeated</c>,
    /// <c>DirectorDefeated</c>, <c>Act3Started</c> и т.д.), читаются через
    /// <see cref="Flag(string)"/> — рефлексией, поэтому файл компилируется и до, и после их появления.
    /// </para>
    /// </summary>
    public static class RunStats
    {
        // ------------------------------------------------------------------ Время

        static float seconds;
        static bool initialized;
        static bool sawFreshRun;
        static int lastDeaths;
        static string pendingDeathLevel;
        static RunStatsDriver driver;

        static readonly Dictionary<string, int> levelDeaths = new Dictionary<string, int>();
        static readonly Dictionary<string, int> killCounters = new Dictionary<string, int>();

        /// <summary>Секунды активного забега (без меню/пауз/карточек).</summary>
        public static float Seconds
        {
            get { return seconds; }
        }

        /// <summary>Создан ли скрытый водитель времени (false до первого кадра Play mode).</summary>
        public static bool DriverAlive
        {
            get { return driver != null; }
        }

        /// <summary>Время забега строкой: «12:34» или «1:02:03».</summary>
        public static string TimeText
        {
            get { return FormatTime(seconds); }
        }

        public static string FormatTime(float totalSeconds)
        {
            int total = Mathf.Max(0, Mathf.FloorToInt(totalSeconds));
            int hours = total / 3600;
            int minutes = (total / 60) % 60;
            int secs = total % 60;
            if (hours > 0)
            {
                return string.Format(CultureInfo.InvariantCulture, "{0}:{1:00}:{2:00}", hours, minutes, secs);
            }

            return string.Format(CultureInfo.InvariantCulture, "{0:00}:{1:00}", minutes, secs);
        }

        /// <summary>Учесть время кадра (вызывается водителем; безопасно и вручную).</summary>
        public static void AddTime(float dt)
        {
            if (dt <= 0f)
            {
                return;
            }

            seconds += Mathf.Min(dt, 0.25f);
        }

        /// <summary>Сбросить таймер и счётчики (новый забег).</summary>
        public static void ResetClock()
        {
            seconds = 0f;
            levelDeaths.Clear();
            killCounters.Clear();
            pendingDeathLevel = null;
            lastDeaths = GameSession.Deaths;
            initialized = true;
        }

        /// <summary>Сброс для автотестов и смоука (не пишет в сейв).</summary>
        public static void ResetClockForTest()
        {
            ResetClock();
            seconds = 0f;
        }

        /// <summary>Детерминированная установка времени для скриншотов/тестов.</summary>
        public static void SetClockForTest(float value)
        {
            seconds = Mathf.Max(0f, value);
            initialized = true;
        }

        // ------------------------------------------------------------------ Счётчики

        /// <summary>
        /// Засчитать победу над записью архива (id записи, например «foyer.usher»).
        /// Вызывать из хука смерти врага, если появится такая возможность.
        /// </summary>
        public static void NotifyKill(string entryId)
        {
            if (string.IsNullOrEmpty(entryId))
            {
                return;
            }

            int value;
            killCounters.TryGetValue(entryId, out value);
            killCounters[entryId] = value + 1;
        }

        /// <summary>Победа над боссом (синоним <see cref="NotifyKill(string)"/> для читаемости хуков).</summary>
        public static void NotifyBossDefeated(string entryId)
        {
            NotifyKill(entryId);
        }

        public static int Kills(string entryId)
        {
            if (string.IsNullOrEmpty(entryId))
            {
                return 0;
            }

            int value;
            return killCounters.TryGetValue(entryId, out value) ? value : 0;
        }

        public static int TotalKills
        {
            get
            {
                int total = 0;
                foreach (KeyValuePair<string, int> pair in killCounters)
                {
                    total += pair.Value;
                }

                return total;
            }
        }

        /// <summary>Сколько раз герой падал на локации за текущий забег.</summary>
        public static int DeathsOnLevel(string levelId)
        {
            if (string.IsNullOrEmpty(levelId))
            {
                return 0;
            }

            int value;
            return levelDeaths.TryGetValue(levelId, out value) ? value : 0;
        }

        /// <summary>Оценка попыток боя с боссом: падения на его локации + сама победа.</summary>
        public static int BossAttempts(string levelId, bool defeated)
        {
            return DeathsOnLevel(levelId) + (defeated ? 1 : 0);
        }

        // ------------------------------------------------------------------ Флаги чужих агентов

        /// <summary>
        /// Безопасное чтение публичного static-поля <see cref="GameSession"/> по имени.
        /// Отсутствующее поле (например, флаг Акта III ещё не влит) даёт false — без исключений.
        /// </summary>
        public static bool Flag(string fieldName)
        {
            FieldInfo field = FindField(fieldName);
            if (field == null || field.FieldType != typeof(bool))
            {
                return false;
            }

            object value = field.GetValue(null);
            return value is bool && (bool)value;
        }

        public static int IntField(string fieldName)
        {
            FieldInfo field = FindField(fieldName);
            if (field == null || field.FieldType != typeof(int))
            {
                return 0;
            }

            object value = field.GetValue(null);
            return value is int ? (int)value : 0;
        }

        public static bool HasField(string fieldName)
        {
            return FindField(fieldName) != null;
        }

        /// <summary>
        /// Записать публичное static-поле-флаг <see cref="GameSession"/>, если оно уже существует.
        /// Возвращает false, если поле ещё не добавлено (например, флаг другого агента).
        /// Так интеграции не ломают компиляцию и не зависят от порядка слияния.
        /// </summary>
        public static bool TrySetFlag(string fieldName)
        {
            FieldInfo field = FindField(fieldName);
            if (field == null || field.FieldType != typeof(bool) || field.IsInitOnly)
            {
                return false;
            }

            field.SetValue(null, true);
            return true;
        }

        static FieldInfo FindField(string fieldName)
        {
            if (string.IsNullOrEmpty(fieldName))
            {
                return null;
            }

            return typeof(GameSession).GetField(fieldName,
                BindingFlags.Public | BindingFlags.Static | BindingFlags.FlattenHierarchy);
        }

        // ------------------------------------------------------------------ Наблюдение

        /// <summary>Один кадр наблюдения (вызывает водитель; публично, чтобы могли дергать тесты).</summary>
        public static void Observe(float dt)
        {
            if (Game.Ctx == null || Game.Ctx.Player == null)
            {
                return;
            }

            ObserveFreshRun();

            if (GameSession.IsDead && string.IsNullOrEmpty(pendingDeathLevel))
            {
                pendingDeathLevel = GameSession.CurrentLevel;
            }

            int deaths = GameSession.Deaths;
            if (!initialized)
            {
                initialized = true;
                lastDeaths = deaths;
            }
            else if (deaths > lastDeaths)
            {
                string level = !string.IsNullOrEmpty(pendingDeathLevel)
                    ? pendingDeathLevel
                    : GameSession.CurrentLevel;
                if (string.IsNullOrEmpty(level))
                {
                    level = "unknown";
                }

                int value;
                levelDeaths.TryGetValue(level, out value);
                levelDeaths[level] = value + (deaths - lastDeaths);
                lastDeaths = deaths;
                pendingDeathLevel = null;
            }
            else if (deaths < lastDeaths)
            {
                // Сброс забега/новая игра: не тащим счётчики прошлой жизни.
                levelDeaths.Clear();
                lastDeaths = deaths;
                pendingDeathLevel = null;
            }

            if (!TimeFx.Suspended)
            {
                AddTime(dt);
            }
        }

        static void ObserveFreshRun()
        {
            bool fresh = IsFreshRun();
            if (fresh && !sawFreshRun)
            {
                ResetClock();
            }

            sawFreshRun = fresh;
        }

        /// <summary>
        /// Начало нового забега: обучение без чекпоинта, без душ/смертей/флагов прогресса.
        /// Так ловим и первый запуск, и демо-цикл после финала, не правя GameSession/SaveManager.
        /// </summary>
        static bool IsFreshRun()
        {
            return GameSession.CurrentLevel == "tutorial"
                   && !GameSession.HasCheckpoint
                   && GameSession.Deaths == 0
                   && GameSession.Souls == 0
                   && !GameSession.BossDefeated
                   && !GameSession.RichterDefeated
                   && !GameSession.BonnieDefeated
                   && !GameSession.TrialCleared
                   && !GameSession.ShadowDefeated
                   && !GameSession.Box13Found
                   && !GameSession.OperaSecretFound
                   && !GameSession.CircusSecretFound
                   && !GameSession.PuppeteerRevealed
                   && !GameSession.PuppeteerDefeated
                   && !GameSession.Act2Started
                   && !Flag("BlackDefeated")
                   && !Flag("DirectorDefeated")
                   && !Flag("FinaleSeen")
                   && GameSession.Bows == 0
                   && GameSession.VisitedLevels.Count <= 1;
        }

        // ------------------------------------------------------------------ Водитель

        sealed class RunStatsDriver : MonoBehaviour
        {
            void Update()
            {
                Observe(Time.unscaledDeltaTime);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            seconds = 0f;
            initialized = false;
            sawFreshRun = false;
            lastDeaths = 0;
            pendingDeathLevel = null;
            driver = null;
            levelDeaths.Clear();
            killCounters.Clear();
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Autostart()
        {
            if (driver != null)
            {
                return;
            }

            var go = new GameObject("~RunStats");
            Object.DontDestroyOnLoad(go);
            driver = go.AddComponent<RunStatsDriver>();
        }
    }
}
