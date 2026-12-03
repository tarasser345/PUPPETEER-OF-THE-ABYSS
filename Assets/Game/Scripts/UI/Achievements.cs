using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Достижения «Аплодисменты зала»: 15 записей на существующих флагах/статистике GameSession
    /// и RunStats, без новых полей в сейве. Персистентность между забегами — PlayerPrefs
    /// (ключ <c>potb.ach.v1.&lt;id&gt;</c>), поэтому SaveData не меняется.
    /// <para>
    /// Скрытый watcher раз в 0.6 с проверяет условия и выдаёт достижения; при выдаче
    /// в правом верхнем углу появляется тост (uGUI + TMP, без PNG), очередь тостов
    /// показывается по одному. Флаги Акта III (<c>BlackDefeated</c>, <c>FinaleSeen</c>,
    /// <c>TrueEnding</c>) читаются через <see cref="RunStats.Flag(string)"/> — рефлексией.
    /// </para>
    /// </summary>
    public static class Achievements
    {
        public const string PrefPrefix = "potb.ach.v1.";

        sealed class Def
        {
            public string Id;
            public Func<bool> Check;
        }

        // Количество записей — 15; правки списка безопасны, ключи локализации: ach.<id>.title/.desc.
        static readonly Def[] defs =
        {
            DefOf("first_fall", () => GameSession.Deaths >= 1),
            DefOf("fallen_25", () => GameSession.Deaths >= 25),
            DefOf("first_bow", () => GameSession.Bows >= 1),
            DefOf("first_secret", () =>
                GameSession.Box13Found || GameSession.OperaSecretFound
                || GameSession.CircusSecretFound || GameSession.ShadowDefeated),
            DefOf("all_secrets", () =>
                GameSession.Box13Found && GameSession.OperaSecretFound
                && GameSession.CircusSecretFound && GameSession.ShadowDefeated),
            DefOf("usher_down", () => GameSession.BossDefeated),
            DefOf("richter_down", () => GameSession.RichterDefeated),
            DefOf("bonnie_down", () => GameSession.BonnieDefeated),
            DefOf("trial_cleared", () => GameSession.TrialCleared),
            DefOf("book_read", () => RunStats.Flag("BookRead")),
            DefOf("twist_seen", () => GameSession.PuppeteerRevealed),
            DefOf("act2_started", () => GameSession.Act2Started),
            DefOf("puppeteer_down", () => GameSession.PuppeteerDefeated),
            DefOf("black_down", () => RunStats.Flag("BlackDefeated")),
            DefOf("finale_seen", () => RunStats.Flag("FinaleSeen") || RunStats.Flag("TrueEnding"))
        };

        static readonly HashSet<string> unlocked = new HashSet<string>();
        static readonly Queue<string> toastQueue = new Queue<string>();
        static bool loaded;
        static AchievementsWatcher watcher;

        /// <summary>
        /// Авто-проверка условий watcher'ом. Для детерминированных скриншотов корень может
        /// выставить false: тосты, выданные вручную, всё равно показываются.
        /// </summary>
        public static bool AutoEvaluate = true;

        // ------------------------------------------------------------------ Публичный API

        /// <summary>Всего достижений в реестре.</summary>
        public static int Total
        {
            get { return defs.Length; }
        }

        /// <summary>Синоним <see cref="Total"/> (для читаемости в смоуке).</summary>
        public static int Count
        {
            get { return defs.Length; }
        }

        /// <summary>Сколько достижений уже открыто (читается из PlayerPrefs).</summary>
        public static int UnlockedCount
        {
            get
            {
                LoadSaved();
                return unlocked.Count;
            }
        }

        public static int LockedCount
        {
            get { return Total - UnlockedCount; }
        }

        public static bool AllUnlocked
        {
            get { return UnlockedCount >= Total; }
        }

        public static bool WatcherAlive
        {
            get { return watcher != null; }
        }

        /// <summary>Сколько тостов стоит в очереди (не считая показанный).</summary>
        public static int PendingToasts
        {
            get { return toastQueue.Count; }
        }

        public static bool ToastVisible
        {
            get { return watcher != null && watcher.IsVisible; }
        }

        public static string IdAt(int index)
        {
            if (index < 0 || index >= defs.Length)
            {
                return string.Empty;
            }

            return defs[index].Id;
        }

        public static string TitleKeyAt(int index)
        {
            return "ach." + IdAt(index) + ".title";
        }

        public static string DescKeyAt(int index)
        {
            return "ach." + IdAt(index) + ".desc";
        }

        public static bool IsUnlockedAt(int index)
        {
            return IsUnlocked(IdAt(index));
        }

        public static bool IsUnlocked(string id)
        {
            if (string.IsNullOrEmpty(id))
            {
                return false;
            }

            LoadSaved();
            return unlocked.Contains(id);
        }

        /// <summary>Проверить все условия и выдать новые достижения (с тостами).</summary>
        public static int Evaluate()
        {
            return EvaluateInternal(true);
        }

        /// <summary>Выдать достижение вручную (например, из дебаг-меню или смоука).</summary>
        public static bool Grant(string id)
        {
            LoadSaved();
            Def def = Find(id);
            if (def == null || unlocked.Contains(def.Id))
            {
                return false;
            }

            Unlock(def, true);
            return true;
        }

        /// <summary>Синоним <see cref="Grant(string)"/> для читаемости внешних вызовов.</summary>
        public static bool Unlock(string id)
        {
            return Grant(id);
        }

        /// <summary>API автотестов: выдать достижение по id, если оно ещё закрыто.</summary>
        public static bool GrantForTest(string id)
        {
            return Grant(id);
        }

        /// <summary>API автотестов: принудительно показать тост, не меняя статус (скриншоты).</summary>
        public static bool ShowToastForTest(string id)
        {
            Def def = Find(id);
            if (def == null)
            {
                return false;
            }

            EnsureWatcher();
            EnqueueToast(def.Id);
            return true;
        }

        /// <summary>API автотестов: сбросить достижения и очередь (чистит только PlayerPrefs-ключи архива).</summary>
        public static void ResetForTest()
        {
            LoadSaved();
            for (int i = 0; i < defs.Length; i++)
            {
                PlayerPrefs.DeleteKey(PrefPrefix + defs[i].Id);
            }

            PlayerPrefs.Save();
            unlocked.Clear();
            toastQueue.Clear();
            if (watcher != null)
            {
                watcher.ResetToast();
            }
        }

        /// <summary>API смоука: Evaluate в тестовом сценарии (то же, что Evaluate).</summary>
        public static int EvaluateForTest()
        {
            return Evaluate();
        }

        // ------------------------------------------------------------------ Внутреннее

        static int EvaluateInternal(bool notify)
        {
            LoadSaved();
            int newly = 0;
            for (int i = 0; i < defs.Length; i++)
            {
                Def def = defs[i];
                if (unlocked.Contains(def.Id))
                {
                    continue;
                }

                bool condition = false;
                try
                {
                    condition = def.Check();
                }
                catch (Exception)
                {
                    condition = false;
                }

                if (!condition)
                {
                    continue;
                }

                Unlock(def, notify);
                newly++;
            }

            return newly;
        }

        static void Unlock(Def def, bool notify)
        {
            unlocked.Add(def.Id);
            PlayerPrefs.SetInt(PrefPrefix + def.Id, 1);
            PlayerPrefs.Save();
            if (notify)
            {
                EnqueueToast(def.Id);
            }
        }

        static void EnqueueToast(string id)
        {
            if (string.IsNullOrEmpty(id) || toastQueue.Contains(id))
            {
                return;
            }

            EnsureWatcher();
            toastQueue.Enqueue(id);
        }

        internal static string DequeueToast()
        {
            return toastQueue.Count > 0 ? toastQueue.Dequeue() : null;
        }

        /// <summary>Служебный тихий проход (без тостов) — при старте забега/из watcher.</summary>
        internal static int EvaluateSilent()
        {
            return EvaluateInternal(false);
        }

        static Def Find(string id)
        {
            if (string.IsNullOrEmpty(id))
            {
                return null;
            }

            for (int i = 0; i < defs.Length; i++)
            {
                if (defs[i].Id == id)
                {
                    return defs[i];
                }
            }

            return null;
        }

        static Def DefOf(string id, Func<bool> check)
        {
            return new Def { Id = id, Check = check };
        }

        static void LoadSaved()
        {
            if (loaded)
            {
                return;
            }

            loaded = true;
            unlocked.Clear();
            for (int i = 0; i < defs.Length; i++)
            {
                if (PlayerPrefs.GetInt(PrefPrefix + defs[i].Id, 0) == 1)
                {
                    unlocked.Add(defs[i].Id);
                }
            }
        }

        static void EnsureWatcher()
        {
            if (watcher != null || !Application.isPlaying)
            {
                return;
            }

            var go = new GameObject("~Achievements");
            UnityEngine.Object.DontDestroyOnLoad(go);
            watcher = go.AddComponent<AchievementsWatcher>();
        }

        // ------------------------------------------------------------------ Старт/сброс

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            loaded = false;
            AutoEvaluate = true;
            unlocked.Clear();
            toastQueue.Clear();
            watcher = null;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Autostart()
        {
            EnsureWatcher();
        }
    }

    /// <summary>
    /// Скрытый водитель достижений: проверяет условия, держит очередь тостов и рисует
    /// тост в правом верхнем углу (uGUI + TMP). Создаётся из <see cref="Achievements"/>.
    /// </summary>
    public class AchievementsWatcher : MonoBehaviour
    {
        const float CheckInterval = 0.6f;
        const float InDuration = 0.22f;
        const float HoldDuration = 2.6f;
        const float OutDuration = 0.3f;
        const float SlideDistance = 120f;

        int phase; // 0 — скрыт, 1 — выезд, 2 — пауза, 3 — уезд
        float timer;
        bool synced;
        float nextCheck;

        CanvasGroup group;
        RectTransform toastRect;
        TMP_Text headerText;
        TMP_Text titleText;
        TMP_Text descText;

        public bool IsVisible
        {
            get { return phase != 0; }
        }

        void Awake()
        {
            Build();
        }

        void Build()
        {
            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(CanvasGroup));
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 210;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            group = canvasGo.GetComponent<CanvasGroup>();
            group.alpha = 0f;
            group.interactable = false;
            group.blocksRaycasts = false;

            Image frame = NewImage("ToastFrame", canvasGo.transform);
            toastRect = frame.rectTransform;
            toastRect.anchorMin = new Vector2(1f, 1f);
            toastRect.anchorMax = new Vector2(1f, 1f);
            toastRect.pivot = new Vector2(1f, 1f);
            toastRect.sizeDelta = new Vector2(560f, 118f);
            toastRect.anchoredPosition = new Vector2(-28f, -88f);
            frame.color = Palette.Gold.WithAlpha(0.42f);

            Image inner = NewImage("ToastInner", frame.rectTransform);
            RectTransform innerRt = inner.rectTransform;
            innerRt.anchorMin = Vector2.zero;
            innerRt.anchorMax = Vector2.one;
            innerRt.offsetMin = new Vector2(2f, 2f);
            innerRt.offsetMax = new Vector2(-2f, -2f);
            inner.color = new Color(0.05f, 0.055f, 0.068f, 0.96f);

            Image accent = NewImage("ToastAccent", innerRt);
            RectTransform accentRt = accent.rectTransform;
            accentRt.anchorMin = new Vector2(0f, 0f);
            accentRt.anchorMax = new Vector2(0f, 1f);
            accentRt.pivot = new Vector2(0f, 0.5f);
            accentRt.sizeDelta = new Vector2(3f, 0f);
            accentRt.anchoredPosition = new Vector2(0f, 0f);
            accent.color = Palette.Amber.WithAlpha(0.9f);

            headerText = NewText("Header", innerRt, 13f, Palette.Amber, TextAlignmentOptions.Left);
            Place(headerText.rectTransform, new Vector2(-6f, 40f), new Vector2(510f, 18f));

            titleText = NewText("Title", innerRt, 21f, Palette.Candle, TextAlignmentOptions.Left);
            Place(titleText.rectTransform, new Vector2(-6f, 14f), new Vector2(510f, 26f));

            descText = NewText("Desc", innerRt, 15f, Palette.Bone.WithAlpha(0.8f),
                TextAlignmentOptions.TopLeft);
            Place(descText.rectTransform, new Vector2(-6f, -22f), new Vector2(510f, 40f));
        }

        void Update()
        {
            AnimateToast();

            if (!synced)
            {
                if (Game.Ctx == null || Game.Ctx.Player == null)
                {
                    return;
                }

                // Первый кадр забега: помечаем уже выполненные условия без шквала тостов.
                Achievements.EvaluateSilent();
                synced = true;
                nextCheck = Time.unscaledTime + CheckInterval;
            }

            if (Time.unscaledTime >= nextCheck)
            {
                nextCheck = Time.unscaledTime + CheckInterval;
                if (Achievements.AutoEvaluate && CanCelebrate())
                {
                    Achievements.Evaluate();
                }
            }

            if (phase == 0 && CanCelebrate())
            {
                string id = Achievements.DequeueToast();
                if (!string.IsNullOrEmpty(id))
                {
                    Show(id);
                }
            }
        }

        static bool CanCelebrate()
        {
            return !CutsceneDirector.IsPlaying && !GameSession.IsDead && !TimeFx.Suspended;
        }

        void Show(string id)
        {
            phase = 1;
            timer = 0f;
            group.alpha = 0f;
            SetToastX(SlideDistance);
            headerText.text = string.Format(L.T("ach.toast.header"), Achievements.UnlockedCount,
                Achievements.Total);
            titleText.text = L.T("ach." + id + ".title");
            descText.text = L.T("ach." + id + ".desc");
        }

        void AnimateToast()
        {
            if (phase == 0)
            {
                return;
            }

            timer += Time.unscaledDeltaTime;
            float alpha;
            float slide;
            switch (phase)
            {
                case 1:
                {
                    float t = Mathf.Clamp01(timer / InDuration);
                    alpha = t;
                    slide = Mathf.Lerp(SlideDistance, 0f, 1f - (1f - t) * (1f - t));
                    if (t >= 1f)
                    {
                        phase = 2;
                        timer = 0f;
                    }

                    break;
                }

                case 2:
                {
                    alpha = 1f;
                    slide = 0f;
                    if (timer >= HoldDuration)
                    {
                        phase = 3;
                        timer = 0f;
                    }

                    break;
                }

                default:
                {
                    float t = Mathf.Clamp01(timer / OutDuration);
                    alpha = 1f - t;
                    slide = Mathf.Lerp(0f, SlideDistance, t);
                    if (t >= 1f)
                    {
                        phase = 0;
                        timer = 0f;
                    }

                    break;
                }
            }

            group.alpha = alpha;
            SetToastX(slide);
        }

        void SetToastX(float slide)
        {
            if (toastRect != null)
            {
                toastRect.anchoredPosition = new Vector2(-28f + slide, -88f);
            }
        }

        /// <summary>Сброс тоста (для тестов).</summary>
        public void ResetToast()
        {
            phase = 0;
            timer = 0f;
            if (group != null)
            {
                group.alpha = 0f;
            }
        }

        Image NewImage(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.raycastTarget = false;
            return image;
        }

        TMP_Text NewText(string name, Transform parent, float size, Color color, TextAlignmentOptions align)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var text = go.AddComponent<TextMeshProUGUI>();
            text.fontSize = size;
            text.color = color;
            text.alignment = align;
            text.raycastTarget = false;
            try
            {
                text.font = TMP_Settings.defaultFontAsset;
            }
            catch (Exception)
            {
                // TMP подставит шрифт по умолчанию.
            }

            return text;
        }

        static void Place(RectTransform rt, Vector2 position, Vector2 size)
        {
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = position;
            rt.sizeDelta = size;
        }
    }
}
