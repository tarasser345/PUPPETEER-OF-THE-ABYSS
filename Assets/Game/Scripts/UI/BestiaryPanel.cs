using System;
using System.Reflection;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// «Архив зала» — процедурный бестиарий и отчёт забега (uGUI + TMP, без картинок и новых ассетов).
    /// Три вкладки: «Враги» (13 записей из docs/15), «Боссы» (акты I–III) и «Забег» (статистика
    /// из <see cref="RunStats"/>). Открывается из меню Кристиана («Архив зала») или клавишей B,
    /// пока не открыто другое меню/кат-сцена/пауза.
    /// <para>
    /// Статусы записей берутся из флагов <see cref="GameSession"/> (побеждён) и посещённых
    /// локаций (встречался). Флаги Акта III, которые добавляет другой агент
    /// (<c>BlackDefeated</c>, <c>DirectorDefeated</c>, <c>Act3Started</c>), читаются рефлексией
    /// через <see cref="RunStats.Flag(string)"/> — панель компилируется и до их появления.
    /// Счётчики побед можно наращивать через <see cref="NotifyEnemyKilled(EnemyKind)"/>
    /// (хук смерти врага добавляется отдельно, чтобы не трогать боевой код).
    /// </para>
    /// </summary>
    public class BestiaryPanel : MonoBehaviour
    {
        public enum Tab
        {
            Enemies = 0,
            Bosses = 1,
            Run = 2,
            Achievements = 3
        }

        const int VisibleRows = 11;
        const int TotalSecrets = 4;

        sealed class Entry
        {
            public string Id;
            public string NameKey;
            public string NameFallbackKey;
            public string LevelId;
            public string DisplayLevelId;
            public string RoleKey;
            public int Hp;
            public int Damage;
            public int Souls;
            public bool Boss;
            public string FlagName;
            public string SeenFlagName;
            public string LoreKey;
            public string Lore2Key;
            public string TacticKey;
            public string WeakKey;
        }

        static Entry[] enemies;
        static Entry[] bosses;
        static PropertyInfo worldMapIsOpenProperty;
        static bool worldMapLookupDone;

        public static BestiaryPanel Instance { get; private set; }

        public static bool IsOpen
        {
            get { return Instance != null && Instance.open; }
        }

        /// <summary>Хоткей B можно выключить извне, если он конфликтует с другим экраном.</summary>
        public static bool HotkeyEnabled = true;

        // Заголовок и вкладки.
        Canvas canvas;
        RectTransform panelRect;
        TMP_Text titleText;
        TMP_Text subtitleText;
        TMP_Text progressText;
        TMP_Text hintText;
        readonly TMP_Text[] tabTexts = new TMP_Text[4];
        readonly Image[] tabLines = new Image[4];
        readonly RectTransform[] tabRects = new RectTransform[4];

        // Список записей.
        RectTransform listRoot;
        RectTransform scrollRail;
        RectTransform scrollThumb;
        readonly RectTransform[] rowRects = new RectTransform[VisibleRows];
        readonly Image[] rowBacks = new Image[VisibleRows];
        readonly TMP_Text[] rowNames = new TMP_Text[VisibleRows];
        readonly TMP_Text[] rowStatuses = new TMP_Text[VisibleRows];

        // Карточка записи.
        RectTransform detailRoot;
        TMP_Text detailName;
        TMP_Text detailStatus;
        TMP_Text detailMeta;
        TMP_Text detailLoreLabel;
        TMP_Text detailLore;
        TMP_Text detailTacticLabel;
        TMP_Text detailTactic;
        TMP_Text detailWeakLabel;
        TMP_Text detailWeak;
        TMP_Text detailFootLeft;
        TMP_Text detailFootRight;
        TMP_Text detailNote;

        // Вкладка «Забег».
        RectTransform runRoot;
        TMP_Text runTitle;
        TMP_Text runTimeLabel;
        TMP_Text runTime;
        TMP_Text runNote;
        readonly TMP_Text[] runLabels = new TMP_Text[11];
        readonly TMP_Text[] runValues = new TMP_Text[11];

        // Вкладка «Награды» (достижения «Аплодисменты»).
        const int RewardRows = 16;
        RectTransform rewardsRoot;
        TMP_Text rewardsTitle;
        TMP_Text rewardsProgress;
        TMP_Text rewardsHint;
        readonly TMP_Text[] rewardRows = new TMP_Text[RewardRows];

        bool open;
        float openedAt;
        float suppressHotkeyUntil;
        Tab tab = Tab.Enemies;
        int selected;
        int scroll;
        int hoverRow = -1;
        int hoverTab = -1;
        bool reflectedOverlayWasOpen;
        int rewardSelected;

        // ------------------------------------------------------------------ Создание

        public static BestiaryPanel Create()
        {
            if (Instance != null)
            {
                return Instance;
            }

            var go = new GameObject("~Bestiary");
            var panel = go.AddComponent<BestiaryPanel>();
            panel.Init();
            panel.canvas.gameObject.SetActive(false);
            Instance = panel;
            return panel;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Instance = null;
            enemies = null;
            bosses = null;
            HotkeyEnabled = true;
            worldMapIsOpenProperty = null;
            worldMapLookupDone = false;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoCreate()
        {
            // Панель нужна для хоткея B; холст спрятан, пока панель не открыта.
            if (Instance == null)
            {
                Create();
            }
        }

        void Init()
        {
            EnsureData();

            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 132;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            Image back = NewImage("Backdrop", canvasGo.transform);
            Stretch(back.rectTransform);
            back.color = new Color(0.015f, 0.018f, 0.026f, 0.9f);

            Image frame = NewImage("Frame", canvasGo.transform);
            Place(frame.rectTransform, Vector2.zero, new Vector2(1660f, 898f));
            frame.color = Palette.Gold.WithAlpha(0.32f);

            Image panel = NewImage("Panel", canvasGo.transform);
            Place(panel.rectTransform, Vector2.zero, new Vector2(1640f, 878f));
            panel.color = new Color(0.045f, 0.05f, 0.062f, 0.985f);
            panelRect = panel.rectTransform;

            BuildHeader(canvasGo.transform);
            BuildTabs(canvasGo.transform);
            BuildList(canvasGo.transform);
            BuildDetail(canvasGo.transform);
            BuildRun(canvasGo.transform);
            BuildRewards(canvasGo.transform);

            hintText = NewText("Hint", canvasGo.transform, 19f, Palette.Bone.WithAlpha(0.62f),
                TextAlignmentOptions.Center);
            Place(hintText.rectTransform, new Vector2(0f, -415f), new Vector2(1600f, 36f));

            Refresh();
        }

        void BuildHeader(Transform parent)
        {
            titleText = NewText("Title", parent, 46f, Palette.Porcelain, TextAlignmentOptions.Center);
            Place(titleText.rectTransform, new Vector2(0f, 398f), new Vector2(700f, 50f));

            subtitleText = NewText("Subtitle", parent, 19f, Palette.Bone.WithAlpha(0.6f),
                TextAlignmentOptions.Center);
            Place(subtitleText.rectTransform, new Vector2(0f, 358f), new Vector2(900f, 26f));

            progressText = NewText("Progress", parent, 20f, Palette.Amber, TextAlignmentOptions.Right);
            Place(progressText.rectTransform, new Vector2(620f, 398f), new Vector2(360f, 40f));

            Image line = NewImage("TopLine", parent);
            Place(line.rectTransform, new Vector2(0f, 340f), new Vector2(1300f, 2f));
            line.color = Palette.Gold.WithAlpha(0.4f);
        }

        void BuildTabs(Transform parent)
        {
            for (int i = 0; i < tabTexts.Length; i++)
            {
                tabTexts[i] = NewText("Tab" + i, parent, 24f, Palette.Bone.WithAlpha(0.55f),
                    TextAlignmentOptions.Center);
                Place(tabTexts[i].rectTransform, new Vector2(TabX(i), 310f), new Vector2(340f, 42f));
                tabRects[i] = tabTexts[i].rectTransform;
                tabTexts[i].text = L.T(TabKey((Tab)i));

                Image line = NewImage("TabLine" + i, parent);
                Place(line.rectTransform, new Vector2(TabX(i), 286f), new Vector2(220f, 3f));
                line.color = Palette.Gold.WithAlpha(0.7f);
                line.enabled = false;
                tabLines[i] = line;
            }
        }

        void BuildList(Transform parent)
        {
            listRoot = NewRect("List", parent);
            Place(listRoot, new Vector2(-565f, 13f), new Vector2(470f, 514f));

            const float startY = 236f;
            const float stepY = 44f;
            for (int i = 0; i < VisibleRows; i++)
            {
                var rowGo = new GameObject("Row" + i, typeof(RectTransform), typeof(Image));
                rowGo.transform.SetParent(listRoot, false);
                Image rowBack = rowGo.GetComponent<Image>();
                rowBack.raycastTarget = false;
                rowBack.color = new Color(0f, 0f, 0f, 0f);
                RectTransform rowRt = rowGo.GetComponent<RectTransform>();
                Place(rowRt, new Vector2(0f, startY - i * stepY), new Vector2(470f, 42f));
                rowRects[i] = rowRt;
                rowBacks[i] = rowBack;

                TMP_Text name = NewText("Name", rowRt, 22f, Palette.Bone.WithAlpha(0.9f),
                    TextAlignmentOptions.Left);
                Place(name.rectTransform, new Vector2(-45f, 0f), new Vector2(330f, 40f));

                TMP_Text status = NewText("Status", rowRt, 16f, Palette.Bone.WithAlpha(0.5f),
                    TextAlignmentOptions.Right);
                Place(status.rectTransform, new Vector2(150f, 0f), new Vector2(160f, 40f));

                rowNames[i] = name;
                rowStatuses[i] = status;
                rowGo.SetActive(false);
            }

            // Полоса прокрутки: тонкая, как театральный сбор.
            Image rail = NewImage("ScrollRail", parent);
            Place(rail.rectTransform, new Vector2(-318f, 13f), new Vector2(4f, 514f));
            rail.color = Palette.Bone.WithAlpha(0.12f);
            scrollRail = rail.rectTransform;

            Image thumb = NewImage("ScrollThumb", parent);
            Place(thumb.rectTransform, new Vector2(-318f, 13f), new Vector2(4f, 120f));
            thumb.color = Palette.Gold.WithAlpha(0.65f);
            scrollThumb = thumb.rectTransform;
        }

        void BuildDetail(Transform parent)
        {
            detailRoot = NewRect("DetailCard", parent);
            Place(detailRoot, new Vector2(310f, -62f), new Vector2(1000f, 660f));

            Image cardBack = NewImage("CardBack", detailRoot);
            Stretch(cardBack.rectTransform);
            cardBack.color = Palette.Deep.WithAlpha(0.85f);

            Image accent = NewImage("CardAccent", detailRoot);
            Place(accent.rectTransform, new Vector2(-498f, 0f), new Vector2(3f, 620f));
            accent.color = Palette.Gold.WithAlpha(0.5f);

            detailName = NewText("Name", detailRoot, 32f, Palette.Porcelain, TextAlignmentOptions.Left);
            Place(detailName.rectTransform, new Vector2(-30f, 288f), new Vector2(860f, 48f));

            detailStatus = NewText("Status", detailRoot, 20f, Palette.Amber, TextAlignmentOptions.Right);
            Place(detailStatus.rectTransform, new Vector2(345f, 288f), new Vector2(270f, 40f));

            detailMeta = NewText("Meta", detailRoot, 19f, Palette.Bone.WithAlpha(0.75f),
                TextAlignmentOptions.Left);
            Place(detailMeta.rectTransform, new Vector2(0f, 250f), new Vector2(960f, 34f));

            Image line = NewImage("DetailLine", detailRoot);
            Place(line.rectTransform, new Vector2(0f, 224f), new Vector2(960f, 2f));
            line.color = Palette.Gold.WithAlpha(0.3f);

            detailLoreLabel = NewText("LoreLabel", detailRoot, 18f, Palette.Amber.WithAlpha(0.85f),
                TextAlignmentOptions.Left);
            Place(detailLoreLabel.rectTransform, new Vector2(0f, 202f), new Vector2(960f, 26f));

            // Фаза 2: описания справа увеличены 19 -> 22 pt (+3). Блоки ниже сдвинуты,
            // чтобы длинные лор-тексты (5 строк + абзац) не наезжали на «Тактику»/«Слабости».
            detailLore = NewText("Lore", detailRoot, 22f, Palette.Bone.WithAlpha(0.92f),
                TextAlignmentOptions.TopLeft);
            Place(detailLore.rectTransform, new Vector2(0f, 91f), new Vector2(960f, 190f));
            detailLore.enableAutoSizing = true;
            detailLore.fontSizeMin = 19f;
            detailLore.fontSizeMax = 22f;

            detailTacticLabel = NewText("TacticLabel", detailRoot, 18f, Palette.Amber.WithAlpha(0.85f),
                TextAlignmentOptions.Left);
            Place(detailTacticLabel.rectTransform, new Vector2(0f, -24f), new Vector2(960f, 24f));

            detailTactic = NewText("Tactic", detailRoot, 22f, Palette.Bone.WithAlpha(0.92f),
                TextAlignmentOptions.TopLeft);
            Place(detailTactic.rectTransform, new Vector2(0f, -66f), new Vector2(960f, 56f));
            detailTactic.enableAutoSizing = true;
            detailTactic.fontSizeMin = 19f;
            detailTactic.fontSizeMax = 22f;

            detailWeakLabel = NewText("WeakLabel", detailRoot, 18f, Palette.Amber.WithAlpha(0.85f),
                TextAlignmentOptions.Left);
            Place(detailWeakLabel.rectTransform, new Vector2(0f, -110f), new Vector2(960f, 24f));

            detailWeak = NewText("Weak", detailRoot, 22f, Palette.Bone.WithAlpha(0.92f),
                TextAlignmentOptions.TopLeft);
            Place(detailWeak.rectTransform, new Vector2(0f, -152f), new Vector2(960f, 56f));
            detailWeak.enableAutoSizing = true;
            detailWeak.fontSizeMin = 19f;
            detailWeak.fontSizeMax = 22f;

            Image line2 = NewImage("DetailLine2", detailRoot);
            Place(line2.rectTransform, new Vector2(0f, -190f), new Vector2(960f, 2f));
            line2.color = Palette.Gold.WithAlpha(0.3f);

            detailFootLeft = NewText("FootLeft", detailRoot, 20f, Palette.Amber, TextAlignmentOptions.Left);
            Place(detailFootLeft.rectTransform, new Vector2(-250f, -213f), new Vector2(460f, 30f));

            detailFootRight = NewText("FootRight", detailRoot, 20f, Palette.Amber, TextAlignmentOptions.Right);
            Place(detailFootRight.rectTransform, new Vector2(250f, -213f), new Vector2(460f, 30f));

            detailNote = NewText("Note", detailRoot, 17f, Palette.Bone.WithAlpha(0.5f),
                TextAlignmentOptions.Center);
            Place(detailNote.rectTransform, new Vector2(0f, -253f), new Vector2(960f, 42f));

            detailLoreLabel.text = L.T("bestiary.lore.label");
            detailTacticLabel.text = L.T("bestiary.tactic.label");
            detailWeakLabel.text = L.T("bestiary.weak.label");
        }

        void BuildRun(Transform parent)
        {
            runRoot = NewRect("RunCard", parent);
            Place(runRoot, new Vector2(0f, -62f), new Vector2(1380f, 660f));

            Image cardBack = NewImage("RunBack", runRoot);
            Stretch(cardBack.rectTransform);
            cardBack.color = Palette.Deep.WithAlpha(0.85f);

            Image accent = NewImage("RunAccent", runRoot);
            Place(accent.rectTransform, new Vector2(-688f, 0f), new Vector2(3f, 620f));
            accent.color = Palette.Gold.WithAlpha(0.5f);

            runTitle = NewText("RunTitle", runRoot, 30f, Palette.Porcelain, TextAlignmentOptions.Left);
            Place(runTitle.rectTransform, new Vector2(-330f, 288f), new Vector2(660f, 40f));

            runTimeLabel = NewText("RunTimeLabel", runRoot, 20f, Palette.Bone.WithAlpha(0.7f),
                TextAlignmentOptions.Left);
            Place(runTimeLabel.rectTransform, new Vector2(-330f, 244f), new Vector2(640f, 30f));

            runTime = NewText("RunTime", runRoot, 38f, Palette.Amber, TextAlignmentOptions.Right);
            Place(runTime.rectTransform, new Vector2(340f, 240f), new Vector2(640f, 46f));

            Image line = NewImage("RunLine", runRoot);
            Place(line.rectTransform, new Vector2(0f, 204f), new Vector2(1300f, 2f));
            line.color = Palette.Gold.WithAlpha(0.3f);

            const float startY = 168f;
            const float stepY = 40f;
            for (int i = 0; i < runLabels.Length; i++)
            {
                runLabels[i] = NewText("RunLabel" + i, runRoot, 21f, Palette.Bone.WithAlpha(0.78f),
                    TextAlignmentOptions.Left);
                Place(runLabels[i].rectTransform, new Vector2(-330f, startY - i * stepY),
                    new Vector2(640f, 30f));

                runValues[i] = NewText("RunValue" + i, runRoot, 21f, Palette.Candle,
                    TextAlignmentOptions.Right);
                Place(runValues[i].rectTransform, new Vector2(340f, startY - i * stepY),
                    new Vector2(640f, 30f));
            }

            runNote = NewText("RunNote", runRoot, 17f, Palette.Bone.WithAlpha(0.5f),
                TextAlignmentOptions.Center);
            Place(runNote.rectTransform, new Vector2(0f, -278f), new Vector2(1300f, 34f));

            runTitle.text = L.T("bestiary.run.title");
            runTimeLabel.text = L.T("bestiary.run.time");
            runNote.text = L.T("bestiary.run.note");
        }

        /// <summary>Вкладка «Награды»: список достижений «Аплодисменты» и прогресс x/y.</summary>
        void BuildRewards(Transform parent)
        {
            rewardsRoot = NewRect("RewardsCard", parent);
            Place(rewardsRoot, new Vector2(0f, -62f), new Vector2(1380f, 660f));

            Image cardBack = NewImage("RewardsBack", rewardsRoot);
            Stretch(cardBack.rectTransform);
            cardBack.color = Palette.Deep.WithAlpha(0.85f);

            Image accent = NewImage("RewardsAccent", rewardsRoot);
            Place(accent.rectTransform, new Vector2(-688f, 0f), new Vector2(3f, 620f));
            accent.color = Palette.Gold.WithAlpha(0.5f);

            rewardsTitle = NewText("RewardsTitle", rewardsRoot, 30f, Palette.Porcelain,
                TextAlignmentOptions.Left);
            Place(rewardsTitle.rectTransform, new Vector2(-330f, 288f), new Vector2(660f, 40f));

            rewardsProgress = NewText("RewardsProgress", rewardsRoot, 22f, Palette.Amber,
                TextAlignmentOptions.Right);
            Place(rewardsProgress.rectTransform, new Vector2(340f, 288f), new Vector2(640f, 40f));

            rewardsHint = NewText("RewardsHint", rewardsRoot, 17f, Palette.Bone.WithAlpha(0.6f),
                TextAlignmentOptions.Center);
            Place(rewardsHint.rectTransform, new Vector2(0f, 250f), new Vector2(1300f, 26f));

            Image line = NewImage("RewardsLine", rewardsRoot);
            Place(line.rectTransform, new Vector2(0f, 230f), new Vector2(1300f, 2f));
            line.color = Palette.Gold.WithAlpha(0.3f);

            const float startY = 198f;
            const float stepY = 36f;
            for (int i = 0; i < rewardRows.Length; i++)
            {
                rewardRows[i] = NewText("Reward" + i, rewardsRoot, 18f, Palette.Bone.WithAlpha(0.6f),
                    TextAlignmentOptions.Left);
                Place(rewardRows[i].rectTransform, new Vector2(0f, startY - i * stepY),
                    new Vector2(1300f, 32f));
                rewardRows[i].gameObject.SetActive(false);
            }
        }

        void RefreshRewards()
        {
            rewardsTitle.text = L.T("bestiary.rewards.title");
            rewardsHint.text = L.T("bestiary.rewards.hint");
            rewardsProgress.text = string.Format(L.T("bestiary.rewards.progress"),
                Achievements.UnlockedCount, Achievements.Total);

            int total = Mathf.Min(Achievements.Total, rewardRows.Length);
            if (rewardSelected >= total)
            {
                rewardSelected = Mathf.Max(0, total - 1);
            }

            for (int i = 0; i < rewardRows.Length; i++)
            {
                bool visible = i < total;
                rewardRows[i].gameObject.SetActive(visible);
                if (!visible)
                {
                    continue;
                }

                bool unlocked = Achievements.IsUnlockedAt(i);
                bool highlighted = i == rewardSelected;
                rewardRows[i].text = (highlighted ? "> " : "  ")
                                     + (unlocked ? "[+] " : "[ ] ")
                                     + L.T(Achievements.TitleKeyAt(i))
                                     + " — " + L.T(Achievements.DescKeyAt(i));
                rewardRows[i].color = highlighted
                    ? Palette.Amber
                    : unlocked
                        ? Palette.Candle
                        : Palette.Bone.WithAlpha(0.45f);
            }
        }

        // ------------------------------------------------------------------ Открытие

        public void Open()
        {
            Open(tab);
        }

        public void Open(Tab desiredTab)
        {
            if (open)
            {
                return;
            }

            open = true;
            openedAt = Time.unscaledTime;
            hoverRow = -1;
            hoverTab = -1;
            tab = desiredTab;
            selected = 0;
            scroll = 0;
            rewardSelected = 0;
            canvas.gameObject.SetActive(true);
            TimeFx.Suspended = true;
            if (Game.Hud != null)
            {
                Game.Hud.SetPrompt(null);
                Game.Hud.SetHint(null);
            }

            Refresh();
        }

        public void Close()
        {
            if (!open)
            {
                return;
            }

            open = false;
            canvas.gameObject.SetActive(false);
            // Если Esc успел открыть паузу в этом же кадре — не снимаем её заморозку.
            bool pauseOpen = Game.Ctx != null && Game.Ctx.Pause != null && Game.Ctx.Pause.Paused;
            TimeFx.Suspended = pauseOpen;
            suppressHotkeyUntil = Time.unscaledTime + 0.25f;
        }

        // ------------------------------------------------------------------ Обновление

        void Update()
        {
            Keyboard keyboard = Keyboard.current;

            if (!open)
            {
                // Карта (другой агент) закрывается по B. Если она была открыта в прошлом кадре,
                // не открываем архив на том же нажатии: порядок Update заранее неизвестен.
                bool overlayOpen = ReflectedOverlayOpen("WorldMap");
                bool overlayWasOpen = reflectedOverlayWasOpen;
                reflectedOverlayWasOpen = overlayOpen;

                if (HotkeyEnabled && keyboard != null
                    && Time.unscaledTime >= suppressHotkeyUntil
                    && keyboard[Key.B].wasPressedThisFrame
                    && !overlayOpen && !overlayWasOpen
                    && CanOpenFromHotkey())
                {
                    Open();
                }

                return;
            }

            if (Time.unscaledTime - openedAt < 0.22f)
            {
                return;
            }

            HandleMouse();

            if (keyboard == null)
            {
                return;
            }

            if (keyboard[Key.B].wasPressedThisFrame || keyboard[Key.Escape].wasPressedThisFrame
                || keyboard[Key.E].wasPressedThisFrame || keyboard[Key.Enter].wasPressedThisFrame)
            {
                Close();
                return;
            }

            if (keyboard[Key.Tab].wasPressedThisFrame
                || keyboard[Key.RightArrow].wasPressedThisFrame
                || keyboard[Key.D].wasPressedThisFrame)
            {
                CycleTab(1);
                return;
            }

            if (keyboard[Key.LeftArrow].wasPressedThisFrame || keyboard[Key.A].wasPressedThisFrame)
            {
                CycleTab(-1);
                return;
            }

            if (keyboard[Key.Digit1].wasPressedThisFrame)
            {
                SetTab(Tab.Enemies);
            }
            else if (keyboard[Key.Digit2].wasPressedThisFrame)
            {
                SetTab(Tab.Bosses);
            }
            else if (keyboard[Key.Digit3].wasPressedThisFrame)
            {
                SetTab(Tab.Run);
            }
            else if (keyboard[Key.Digit4].wasPressedThisFrame)
            {
                SetTab(Tab.Achievements);
            }

            if (keyboard[Key.W].wasPressedThisFrame || keyboard[Key.UpArrow].wasPressedThisFrame)
            {
                if (tab == Tab.Achievements)
                {
                    MoveRewardSelection(-1);
                }
                else
                {
                    MoveSelection(-1);
                }
            }
            else if (keyboard[Key.S].wasPressedThisFrame || keyboard[Key.DownArrow].wasPressedThisFrame)
            {
                if (tab == Tab.Achievements)
                {
                    MoveRewardSelection(1);
                }
                else
                {
                    MoveSelection(1);
                }
            }

            // Пока архив открыт, игра стоит: если пауза/другой экран снял заморозку,
            // возвращаем её (иначе за спиной побежит время).
            if (open && !TimeFx.Suspended)
            {
                TimeFx.Suspended = true;
            }
        }

        void HandleMouse()
        {
            Mouse mouse = Mouse.current;
            if (mouse == null)
            {
                return;
            }

            Vector2 pointer = mouse.position.ReadValue();
            bool clicked = mouse.leftButton.wasPressedThisFrame;

            int newHoverTab = -1;
            for (int i = 0; i < tabRects.Length; i++)
            {
                if (RectTransformUtility.RectangleContainsScreenPoint(tabRects[i], pointer, null))
                {
                    newHoverTab = i;
                    break;
                }
            }

            int newHoverRow = -1;
            if (IsListTab)
            {
                for (int i = 0; i < rowRects.Length; i++)
                {
                    if (rowRects[i].gameObject.activeSelf
                        && RectTransformUtility.RectangleContainsScreenPoint(rowRects[i], pointer, null))
                    {
                        newHoverRow = scroll + i;
                        break;
                    }
                }
            }

            if (newHoverTab != hoverTab || newHoverRow != hoverRow)
            {
                hoverTab = newHoverTab;
                hoverRow = newHoverRow;
                RefreshTabs();
                RefreshList();
            }

            if (clicked)
            {
                if (hoverTab >= 0)
                {
                    SetTab((Tab)hoverTab);
                }
                else if (hoverRow >= 0)
                {
                    SelectIndex(hoverRow);
                }
                else if (tab == Tab.Achievements && TrySelectRewardAt(pointer))
                {
                    // Клик по награде — только выделение строки.
                }
                else if (!RectTransformUtility.RectangleContainsScreenPoint(panelRect, pointer, null))
                {
                    Close();
                }
            }

            Vector2 wheel = mouse.scroll.ReadValue();
            if (Mathf.Abs(wheel.y) > 0.1f && IsListTab)
            {
                ScrollBy(wheel.y > 0f ? -1 : 1);
            }
        }

        /// <summary>Вкладки со списком записей (у «Забега» и «Наград» список свой).</summary>
        bool IsListTab
        {
            get { return tab == Tab.Enemies || tab == Tab.Bosses; }
        }

        // ------------------------------------------------------------------ Навигация

        void CycleTab(int direction)
        {
            int count = tabTexts.Length;
            int next = ((int)tab + direction + count) % count;
            SetTab((Tab)next);
        }

        public void SetTab(Tab desiredTab)
        {
            tab = desiredTab;
            selected = 0;
            scroll = 0;
            hoverRow = -1;
            rewardSelected = 0;
            Refresh();
        }

        void MoveRewardSelection(int direction)
        {
            int total = Achievements.Total;
            if (total <= 0)
            {
                return;
            }

            rewardSelected = (rewardSelected + direction + total) % total;
            RefreshRewards();
        }

        /// <summary>Выделить награду по клику мыши; true — если клик попал в строку.</summary>
        bool TrySelectRewardAt(Vector2 pointer)
        {
            for (int i = 0; i < rewardRows.Length; i++)
            {
                if (!rewardRows[i].gameObject.activeSelf)
                {
                    continue;
                }

                if (RectTransformUtility.RectangleContainsScreenPoint(rewardRows[i].rectTransform,
                        pointer, null))
                {
                    rewardSelected = i;
                    RefreshRewards();
                    return true;
                }
            }

            return false;
        }

        void MoveSelection(int direction)
        {
            Entry[] list = ListForTab();
            if (list == null || list.Length == 0)
            {
                return;
            }

            int count = list.Length;
            selected = (selected + direction + count) % count;
            EnsureSelectionVisible(count);
            RefreshList();
            RefreshDetail();
        }

        void SelectIndex(int index)
        {
            Entry[] list = ListForTab();
            if (list == null || index < 0 || index >= list.Length)
            {
                return;
            }

            selected = index;
            EnsureSelectionVisible(list.Length);
            RefreshList();
            RefreshDetail();
        }

        void ScrollBy(int delta)
        {
            Entry[] list = ListForTab();
            if (list == null)
            {
                return;
            }

            int maxScroll = Mathf.Max(0, list.Length - VisibleRows);
            scroll = Mathf.Clamp(scroll + delta, 0, maxScroll);
            RefreshList();
        }

        void EnsureSelectionVisible(int count)
        {
            int maxScroll = Mathf.Max(0, count - VisibleRows);
            if (selected < scroll)
            {
                scroll = selected;
            }
            else if (selected >= scroll + VisibleRows)
            {
                scroll = selected - VisibleRows + 1;
            }

            scroll = Mathf.Clamp(scroll, 0, maxScroll);
        }

        // ------------------------------------------------------------------ Отрисовка

        void Refresh()
        {
            if (canvas == null)
            {
                return;
            }

            titleText.text = L.T("bestiary.title");
            subtitleText.text = L.T("bestiary.subtitle");
            hintText.text = L.T("bestiary.hint");
            progressText.text = string.Format(L.T("bestiary.progress"), DiscoveredCount(), TotalEntries());

            bool runTab = tab == Tab.Run;
            bool rewardsTab = tab == Tab.Achievements;
            bool listTab = IsListTab;
            listRoot.gameObject.SetActive(listTab);
            detailRoot.gameObject.SetActive(listTab);
            runRoot.gameObject.SetActive(runTab);
            rewardsRoot.gameObject.SetActive(rewardsTab);
            if (!listTab)
            {
                scrollRail.gameObject.SetActive(false);
                scrollThumb.gameObject.SetActive(false);
            }

            RefreshTabs();
            if (runTab)
            {
                RefreshRun();
            }
            else if (rewardsTab)
            {
                RefreshRewards();
            }
            else
            {
                RefreshList();
                RefreshDetail();
            }
        }

        void RefreshTabs()
        {
            if (tabTexts[0] == null)
            {
                return;
            }

            for (int i = 0; i < tabTexts.Length; i++)
            {
                bool active = (int)tab == i;
                bool hover = hoverTab == i;
                tabTexts[i].text = (active ? "> " : "  ") + L.T(TabKey((Tab)i));
                tabTexts[i].color = active
                    ? Palette.Candle
                    : hover
                        ? Palette.Bone
                        : Palette.Bone.WithAlpha(0.55f);
                tabLines[i].enabled = active;
            }
        }

        void RefreshList()
        {
            Entry[] list = ListForTab();
            int count = list == null ? 0 : list.Length;
            if (selected >= count)
            {
                selected = count > 0 ? count - 1 : 0;
            }

            for (int i = 0; i < VisibleRows; i++)
            {
                int index = scroll + i;
                bool visible = list != null && index < count;
                rowRects[i].gameObject.SetActive(visible);
                if (!visible)
                {
                    continue;
                }

                Entry entry = list[index];
                rowNames[i].text = (index + 1) + ". " + EntryName(entry);
                rowStatuses[i].text = ShortStatus(entry);
                bool isSelected = index == selected;
                bool isHover = index == hoverRow;
                rowBacks[i].color = isSelected
                    ? Palette.Gold.WithAlpha(0.2f)
                    : isHover
                        ? Palette.Bone.WithAlpha(0.07f)
                        : new Color(0f, 0f, 0f, 0f);

                if (isSelected)
                {
                    rowNames[i].color = Palette.Candle;
                    rowStatuses[i].color = Palette.Amber.WithAlpha(0.95f);
                }
                else
                {
                    rowNames[i].color = Palette.Bone.WithAlpha(0.88f);
                    rowStatuses[i].color = IsRecorded(entry)
                        ? Palette.Amber.WithAlpha(0.7f)
                        : Palette.Bone.WithAlpha(0.4f);
                }
            }

            UpdateScrollThumb(count);
        }

        void UpdateScrollThumb(int count)
        {
            bool scrollable = count > VisibleRows;
            scrollThumb.gameObject.SetActive(scrollable);
            scrollRail.gameObject.SetActive(scrollable);
            if (!scrollable)
            {
                return;
            }

            float railHeight = 514f;
            float visible = Mathf.Min(VisibleRows, Mathf.Max(1, count));
            int maxScroll = Mathf.Max(0, count - VisibleRows);
            float thumbHeight = Mathf.Max(32f, railHeight * (visible / Mathf.Max(1, (float)count)));
            float progress = maxScroll > 0 ? (float)scroll / maxScroll : 0f;
            float top = 13f + railHeight * 0.5f;
            float thumbY = top - thumbHeight * 0.5f - (railHeight - thumbHeight) * progress;
            Place(scrollThumb, new Vector2(-318f, thumbY), new Vector2(4f, thumbHeight));
        }

        void RefreshDetail()
        {
            Entry entry = SelectedEntry();
            if (entry == null)
            {
                detailName.text = L.T("bestiary.list.empty");
                detailStatus.text = string.Empty;
                detailMeta.text = string.Empty;
                detailLore.text = string.Empty;
                detailTactic.text = string.Empty;
                detailWeak.text = string.Empty;
                detailFootLeft.text = string.Empty;
                detailFootRight.text = string.Empty;
                detailNote.text = L.T("bestiary.list.empty");
                return;
            }

            bool recorded = IsRecorded(entry);
            detailName.text = EntryName(entry);
            detailStatus.text = StatusText(entry);
            detailStatus.color = entry.Boss && IsDefeated(entry)
                ? Palette.Amber
                : recorded
                    ? Palette.Bone.WithAlpha(0.8f)
                    : Palette.Bone.WithAlpha(0.42f);

            if (entry.Boss)
            {
                detailMeta.text = string.Format(L.T("bestiary.meta.boss"),
                    LevelName(DisplayLevel(entry)), L.T(entry.RoleKey), HpText(entry));
            }
            else
            {
                detailMeta.text = string.Format(L.T("bestiary.meta.enemy"),
                    LevelName(DisplayLevel(entry)), L.T(entry.RoleKey), HpText(entry), entry.Damage, entry.Souls);
            }

            detailLore.text = LoreText(entry);
            detailTactic.text = L.T(entry.TacticKey);
            detailWeak.text = L.T(entry.WeakKey);

            if (entry.Boss)
            {
                int kills = Mathf.Max(IsDefeated(entry) ? 1 : 0, RunStats.Kills(entry.Id));
                int attempts = RunStats.BossAttempts(entry.LevelId, IsDefeated(entry));
                detailFootLeft.text = string.Format(L.T("bestiary.kills"), kills);
                detailFootRight.text = string.Format(L.T("bestiary.attempts"), attempts);
            }
            else
            {
                int kills = RunStats.Kills(entry.Id);
                if (kills > 0)
                {
                    detailFootLeft.text = string.Format(L.T("bestiary.kills"), kills);
                }
                else
                {
                    detailFootLeft.text = string.Format(L.T("bestiary.meta.souls"), entry.Souls);
                }

                detailFootRight.text = string.Format(L.T("bestiary.deaths_level"),
                    RunStats.DeathsOnLevel(entry.LevelId));
            }

            detailNote.text = recorded ? L.T("bestiary.note.met") : L.T("bestiary.note.not_met");
        }

        void RefreshRun()
        {
            runTime.text = RunStats.TimeText;
            runLabels[0].text = L.T("bestiary.run.location");
            runValues[0].text = LevelName(GameSession.CurrentLevel);

            runLabels[1].text = L.T("bestiary.run.act");
            runValues[1].text = ActText();

            runLabels[2].text = L.T("bestiary.run.deaths");
            runValues[2].text = GameSession.Deaths.ToString();

            runLabels[3].text = L.T("bestiary.run.souls");
            runValues[3].text = GameSession.Souls.ToString();

            runLabels[4].text = L.T("bestiary.run.secrets");
            runValues[4].text = string.Format(L.T("bestiary.run.value_of"), SecretsFound(), TotalSecrets);

            runLabels[5].text = L.T("bestiary.run.bosses");
            runValues[5].text = string.Format(L.T("bestiary.run.value_of"), BossesDefeatedCount(), bosses.Length);

            runLabels[6].text = L.T("bestiary.run.bows");
            runValues[6].text = GameSession.Bows.ToString();

            runLabels[7].text = L.T("bestiary.run.curtains");
            runValues[7].text = GameSession.CutCurtains.Count.ToString();

            runLabels[8].text = L.T("bestiary.run.levels");
            runValues[8].text = GameSession.VisitedLevels.Count.ToString();

            runLabels[9].text = L.T("bestiary.run.trial");
            runValues[9].text = GameSession.TrialCleared
                ? L.T("bestiary.run.trial_done")
                : L.T("bestiary.run.trial_not_done");

            runLabels[10].text = L.T("bestiary.run.archive");
            runValues[10].text = string.Format(L.T("bestiary.run.value_of"), DiscoveredCount(), TotalEntries());
        }

        // ------------------------------------------------------------------ Данные записей

        static void EnsureData()
        {
            if (enemies != null)
            {
                return;
            }

            enemies = new[]
            {
                Enemy("usher", "foyer.usher", "foyer", "bestiary.role.normal", 20, 3, 2),
                Enemy("porter", "foyer.porter", "foyer", "bestiary.role.normal", 24, 4, 2),
                Enemy("mirror", "foyer.mirror_double", "foyer", "bestiary.role.elite", 28, 4, 3),
                Enemy("conductor", "opera.conductor", "opera", "bestiary.role.elite", 22, 3, 4),
                Enemy("violinist", "opera.violinist", "opera", "bestiary.role.normal", 18, 4, 2),
                Enemy("chandelier", "opera.chandelier", "opera", "bestiary.role.elite", 30, 5, 4),
                Enemy("juggler", "circus.juggler", "circus", "bestiary.role.normal", 18, 3, 2),
                Enemy("strongman", "circus.strongman", "circus", "bestiary.role.elite", 34, 6, 4),
                Enemy("clown", "circus.clown", "circus", "bestiary.role.normal", 16, 3, 2),
                Enemy("warden", "trial.warden", "trial", "bestiary.role.elite", 38, 6, 8),
                Enemy("judge", "trial.judge", "trial", "bestiary.role.miniboss", 48, 8, 12),
                Enemy("trainee", "tutorial.stumbler", "tutorial", "bestiary.role.normal", 12, 3, 1),
                Enemy("dummy", "arena.rack_dummy", "arena", "bestiary.role.training", 0, 0, 0)
            };

            bosses = new[]
            {
                Boss("usher", "foyer", "foyer", "", "BossDefeated", 60, "bestiary.role.boss"),
                Boss("richter", "opera", "opera", "", "RichterDefeated", 70, "bestiary.role.boss"),
                Boss("bonnie", "circus", "circus", "", "BonnieDefeated", 80, "bestiary.role.boss"),
                Boss("shadow", "", "foyer", "ShadowDefeated", "ShadowDefeated", 45, "bestiary.role.secret"),
                Boss("puppeteer", "", "workshop", "Act2Started", "PuppeteerDefeated", 90, "bestiary.role.boss"),
                Boss("black", "ice", "ice", "Act3Started", "BlackDefeated", 70, "bestiary.role.boss"),
                Boss("director", "cabinet", "cabinet", "BlackDefeated", "DirectorDefeated", 120,
                    "bestiary.role.final")
            };
        }

        static Entry Enemy(string keyId, string fullId, string levelId, string roleKey, int hp, int damage,
            int souls)
        {
            string prefix = "bestiary.enemy." + keyId;
            return new Entry
            {
                Id = fullId,
                NameKey = prefix + ".name",
                NameFallbackKey = string.Empty,
                LevelId = levelId,
                DisplayLevelId = levelId,
                RoleKey = roleKey,
                Hp = hp,
                Damage = damage,
                Souls = souls,
                Boss = false,
                FlagName = string.Empty,
                SeenFlagName = string.Empty,
                LoreKey = prefix + ".lore",
                Lore2Key = string.Empty,
                TacticKey = prefix + ".tactic",
                WeakKey = prefix + ".weak"
            };
        }

        static Entry Boss(string keyId, string levelId, string displayLevelId, string seenFlag, string winFlag,
            int hp, string roleKey)
        {
            string prefix = "bestiary.boss." + keyId;
            bool thirdAct = keyId == "black" || keyId == "director";
            return new Entry
            {
                Id = "boss." + keyId,
                NameKey = "boss." + keyId,
                NameFallbackKey = thirdAct ? prefix + ".name" : string.Empty,
                LevelId = levelId,
                DisplayLevelId = displayLevelId,
                RoleKey = roleKey,
                Hp = hp,
                Damage = 0,
                Souls = 0,
                Boss = true,
                FlagName = winFlag,
                SeenFlagName = seenFlag,
                LoreKey = prefix + ".lore",
                Lore2Key = prefix + ".lore2",
                TacticKey = prefix + ".tactic",
                WeakKey = prefix + ".weak"
            };
        }

        Entry[] ListForTab()
        {
            EnsureData();
            if (tab == Tab.Enemies)
            {
                return enemies;
            }

            if (tab == Tab.Bosses)
            {
                return bosses;
            }

            return null;
        }

        Entry SelectedEntry()
        {
            Entry[] list = ListForTab();
            if (list == null || list.Length == 0)
            {
                return null;
            }

            if (selected < 0)
            {
                selected = 0;
            }

            if (selected >= list.Length)
            {
                selected = list.Length - 1;
            }

            return list[selected];
        }

        // ------------------------------------------------------------------ Статусы и тексты

        static bool IsDefeated(Entry entry)
        {
            return entry.Boss && !string.IsNullOrEmpty(entry.FlagName) && RunStats.Flag(entry.FlagName);
        }

        static bool IsRecorded(Entry entry)
        {
            if (entry.Boss && IsDefeated(entry))
            {
                return true;
            }

            if (!string.IsNullOrEmpty(entry.SeenFlagName) && RunStats.Flag(entry.SeenFlagName))
            {
                return true;
            }

            if (RunStats.Kills(entry.Id) > 0)
            {
                return true;
            }

            return !string.IsNullOrEmpty(entry.LevelId) && GameSession.VisitedLevels.Contains(entry.LevelId);
        }

        static string StatusText(Entry entry)
        {
            if (IsDefeated(entry))
            {
                return L.T("bestiary.status.defeated");
            }

            if (IsRecorded(entry))
            {
                return entry.Boss ? L.T("bestiary.status.met") : L.T("bestiary.status.recorded");
            }

            return L.T("bestiary.status.not_met");
        }

        static string ShortStatus(Entry entry)
        {
            if (IsDefeated(entry))
            {
                return L.T("bestiary.status.defeated");
            }

            return IsRecorded(entry) ? L.T("bestiary.status.met") : L.T("bestiary.status.unknown");
        }

        static string EntryName(Entry entry)
        {
            string value = L.T(entry.NameKey);
            if (IsMissingText(value) && !string.IsNullOrEmpty(entry.NameFallbackKey))
            {
                value = L.T(entry.NameFallbackKey);
            }

            if (IsMissingText(value))
            {
                value = entry.Id.ToUpperInvariant();
            }

            return value;
        }

        static string LoreText(Entry entry)
        {
            string text = L.T(entry.LoreKey);
            if (!string.IsNullOrEmpty(entry.Lore2Key) && !IsMissingText(text))
            {
                string second = L.T(entry.Lore2Key);
                if (!IsMissingText(second))
                {
                    text = text + "\n\n" + second;
                }
            }

            return text;
        }

        static string HpText(Entry entry)
        {
            return entry.Hp > 0 ? entry.Hp.ToString() : L.T("bestiary.hp_unknown");
        }

        static string DisplayLevel(Entry entry)
        {
            return !string.IsNullOrEmpty(entry.DisplayLevelId) ? entry.DisplayLevelId : entry.LevelId;
        }

        static string LevelName(string levelId)
        {
            if (string.IsNullOrEmpty(levelId))
            {
                return L.T("bestiary.level.none");
            }

            string value = L.T("level." + levelId);
            if (IsMissingText(value))
            {
                value = L.T("bestiary.level." + levelId);
            }

            if (IsMissingText(value))
            {
                value = levelId.ToUpperInvariant();
            }

            return value;
        }

        static string ActText()
        {
            if (RunStats.Flag("FinaleSeen") || RunStats.Flag("TrueEnding"))
            {
                return L.T("bestiary.run.act_final");
            }

            if (RunStats.Flag("Act3Started") || RunStats.Flag("BlackDefeated")
                || RunStats.Flag("DirectorDefeated"))
            {
                return L.T("bestiary.run.act3");
            }

            if (GameSession.Act2Started || GameSession.PuppeteerDefeated)
            {
                return L.T("bestiary.run.act2");
            }

            return L.T("bestiary.run.act1");
        }

        static int SecretsFound()
        {
            int count = 0;
            if (GameSession.Box13Found)
            {
                count++;
            }

            if (GameSession.OperaSecretFound)
            {
                count++;
            }

            if (GameSession.CircusSecretFound)
            {
                count++;
            }

            if (GameSession.ShadowDefeated)
            {
                count++;
            }

            return count;
        }

        static int BossesDefeatedCount()
        {
            EnsureData();
            int count = 0;
            for (int i = 0; i < bosses.Length; i++)
            {
                if (IsDefeated(bosses[i]))
                {
                    count++;
                }
            }

            return count;
        }

        static int DiscoveredCount()
        {
            EnsureData();
            int count = 0;
            for (int i = 0; i < enemies.Length; i++)
            {
                if (IsRecorded(enemies[i]))
                {
                    count++;
                }
            }

            for (int i = 0; i < bosses.Length; i++)
            {
                if (IsRecorded(bosses[i]))
                {
                    count++;
                }
            }

            return count;
        }

        static int TotalEntries()
        {
            EnsureData();
            return enemies.Length + bosses.Length;
        }

        static string TabKey(Tab value)
        {
            switch (value)
            {
                case Tab.Bosses:
                    return "bestiary.tab.bosses";
                case Tab.Run:
                    return "bestiary.tab.run";
                case Tab.Achievements:
                    return "bestiary.tab.rewards";
                default:
                    return "bestiary.tab.enemies";
            }
        }

        static float TabX(int index)
        {
            // 4 вкладки: -540 / -180 / 180 / 540.
            return (index - 1.5f) * 360f;
        }

        static bool IsMissingText(string value)
        {
            if (string.IsNullOrEmpty(value))
            {
                return true;
            }

            return value.Length > 1 && value[0] == '[' && value[value.Length - 1] == ']';
        }

        // ------------------------------------------------------------------ Публичный API

        /// <summary>Открыть «Архив зала» (из меню Кристиана).</summary>
        public static void OpenArchive()
        {
            BestiaryPanel panel = Instance != null ? Instance : Create();
            panel.Open();
        }

        /// <summary>Сколько записей уже внесено в архив (для «Книги зала» и статусов).</summary>
        public static int ArchiveDiscovered
        {
            get { return DiscoveredCount(); }
        }

        /// <summary>Всего записей в архиве.</summary>
        public static int ArchiveTotal
        {
            get { return TotalEntries(); }
        }

        /// <summary>Открыть для автотеста/скриншота.</summary>
        public void OpenForTest()
        {
            Open(Tab.Enemies);
        }

        public void OpenForTest(Tab desiredTab)
        {
            Open(desiredTab);
        }

        public Tab CurrentTab
        {
            get { return tab; }
        }

        public int SelectedIndex
        {
            get { return selected; }
        }

        public int ScrollOffset
        {
            get { return scroll; }
        }

        public int EntryCount
        {
            get
            {
                Entry[] list = ListForTab();
                return list == null ? 0 : list.Length;
            }
        }

        public string SelectedEntryId
        {
            get
            {
                Entry entry = SelectedEntry();
                return entry == null ? string.Empty : entry.Id;
            }
        }

        /// <summary>Открыта ли вкладка «Награды» (достижения).</summary>
        public bool IsAchievementsTab
        {
            get { return tab == Tab.Achievements; }
        }

        /// <summary>Всего наград в реестре достижений (для смоука/скриншотов).</summary>
        public int RewardCount
        {
            get { return Achievements.Total; }
        }

        /// <summary>Сколько наград уже открыто (глобально, из PlayerPrefs).</summary>
        public int UnlockedRewardCount
        {
            get { return Achievements.UnlockedCount; }
        }

        /// <summary>Выделенная строка на вкладке «Награды».</summary>
        public int SelectedRewardIndex
        {
            get { return rewardSelected; }
        }

        /// <summary>API смоука: выделить награду по индексу на вкладке «Награды».</summary>
        public bool SelectRewardForTest(int index)
        {
            if (index < 0 || index >= Achievements.Total)
            {
                return false;
            }

            rewardSelected = index;
            if (tab == Tab.Achievements)
            {
                RefreshRewards();
            }

            return true;
        }

        /// <summary>API смоука: листнуть выделение наград (как W/S).</summary>
        public void MoveRewardSelectionForTest(int direction)
        {
            MoveRewardSelection(direction);
        }

        /// <summary>API смоука: открыть архив сразу на вкладке «Награды».</summary>
        public void ShowAchievementsForTest()
        {
            Open(Tab.Achievements);
        }

        public int DiscoveredCountForTest
        {
            get { return DiscoveredCount(); }
        }

        public int TotalEntriesForTest
        {
            get { return TotalEntries(); }
        }

        public bool SelectForTest(int index)
        {
            Entry[] list = ListForTab();
            if (list == null || index < 0 || index >= list.Length)
            {
                return false;
            }

            SelectIndex(index);
            return true;
        }

        public void MoveSelectionForTest(int direction)
        {
            MoveSelection(direction);
        }

        public void ScrollForTest(int delta)
        {
            ScrollBy(delta);
        }

        public void SetTabForTest(Tab desiredTab)
        {
            SetTab(desiredTab);
        }

        public void CloseForTest()
        {
            Close();
        }

        /// <summary>id записи архива для вида врага (для хука убийств).</summary>
        public static string EnemyIdFor(EnemyKind kind)
        {
            switch (kind)
            {
                case EnemyKind.Usher:
                    return "foyer.usher";
                case EnemyKind.Porter:
                    return "foyer.porter";
                case EnemyKind.Mirror:
                    return "foyer.mirror_double";
                case EnemyKind.Conductor:
                    return "opera.conductor";
                case EnemyKind.Violinist:
                    return "opera.violinist";
                case EnemyKind.Chandelier:
                    return "opera.chandelier";
                case EnemyKind.Juggler:
                    return "circus.juggler";
                case EnemyKind.Strongman:
                    return "circus.strongman";
                case EnemyKind.Clown:
                    return "circus.clown";
                case EnemyKind.Warden:
                    return "trial.warden";
                case EnemyKind.Judge:
                    return "trial.judge";
                case EnemyKind.Trainee:
                    return "tutorial.stumbler";
                case EnemyKind.Dummy:
                    return "arena.rack_dummy";
                default:
                    return string.Empty;
            }
        }

        /// <summary>
        /// Учесть убийство врага в счётчике архива. Хук можно добавить в PuppetEnemy.OnDeath
        /// одной строкой: <c>BestiaryPanel.NotifyEnemyKilled(Kind);</c>.
        /// </summary>
        public static void NotifyEnemyKilled(EnemyKind kind)
        {
            string id = EnemyIdFor(kind);
            if (!string.IsNullOrEmpty(id))
            {
                RunStats.NotifyKill(id);
            }
        }

        // ------------------------------------------------------------------ Проверки входа

        static bool CanOpenFromHotkey()
        {
            if (Game.Ctx == null || Game.Ctx.Player == null)
            {
                return false;
            }

            if (Game.Ctx.Player.IsDead || GameSession.IsDead)
            {
                return false;
            }

            if (CutsceneDirector.IsPlaying || TimeFx.Suspended)
            {
                return false;
            }

            if (KrisMenu.IsOpen || LorePanel.IsOpen || ShopUI.IsOpen)
            {
                return false;
            }

            if (Game.Ctx.Pause != null && Game.Ctx.Pause.Paused)
            {
                return false;
            }

            // Карту делает другой агент: проверяем её через рефлексию, чтобы не зависеть от порядка слияния.
            if (ReflectedOverlayOpen("WorldMap"))
            {
                return false;
            }

            return true;
        }

        static bool ReflectedOverlayOpen(string typeName)
        {
            // Кэшируем поиск: тип карты не меняется за время жизни сборки.
            if (worldMapLookupDone && typeName == "WorldMap")
            {
                return ReadStaticBool(worldMapIsOpenProperty);
            }

            PropertyInfo property = FindStaticBoolProperty("Puppeteers." + typeName, "IsOpen");
            if (typeName == "WorldMap")
            {
                worldMapLookupDone = true;
                worldMapIsOpenProperty = property;
            }

            return ReadStaticBool(property);
        }

        static PropertyInfo FindStaticBoolProperty(string fullTypeName, string propertyName)
        {
            try
            {
                Type type = typeof(BestiaryPanel).Assembly.GetType(fullTypeName);
                if (type == null)
                {
                    type = Type.GetType(fullTypeName);
                }

                if (type == null)
                {
                    return null;
                }

                PropertyInfo property = type.GetProperty(propertyName,
                    BindingFlags.Public | BindingFlags.Static | BindingFlags.FlattenHierarchy);
                if (property != null && property.PropertyType == typeof(bool))
                {
                    return property;
                }
            }
            catch (Exception)
            {
                // Отсутствующий/ещё не собранный класс карты не должен ломать архив.
            }

            return null;
        }

        static bool ReadStaticBool(PropertyInfo property)
        {
            if (property == null)
            {
                return false;
            }

            try
            {
                object value = property.GetValue(null, null);
                return value is bool && (bool)value;
            }
            catch (Exception)
            {
                return false;
            }
        }

        // ------------------------------------------------------------------ Утилиты uGUI

        Image NewImage(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.raycastTarget = false;
            return image;
        }

        RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return go.GetComponent<RectTransform>();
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

        static void Stretch(RectTransform rt)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        static void Place(RectTransform rt, Vector2 position, Vector2 size)
        {
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = position;
            rt.sizeDelta = size;
        }

        void OnDestroy()
        {
            if (Instance == this)
            {
                Instance = null;
            }
        }
    }
}
