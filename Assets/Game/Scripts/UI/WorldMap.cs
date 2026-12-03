using System;
using System.Collections.Generic;
using System.Reflection;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Полноэкранная карта зала (M): «план театра» в стиле театральной афиши.
    /// Всё нарисовано процедурно на uGUI + TMP (арт-ассеты не нужны): рамки, ромбы-комнаты,
    /// печати боссов, счётчики, легенда и описание выбранной комнаты.
    ///
    /// Открытие замораживает игру (TimeFx.Suspended + Time.timeScale = 0 с сохранением значения),
    /// не открывается во время смерти, кат-сцен, магазина, меню Кристиана, книги и паузы.
    /// Управление: M — открыть/закрыть, Esc/B — закрыть, WASD/стрелки — выбор,
    /// Enter/E — подробнее, мышь — клик по ромбу. Быстрого перемещения нет: карта только читает.
    /// </summary>
    public class WorldMap : MonoBehaviour
    {
        // ------------------------------------------------------------------ API для автотестов

        public static WorldMap Instance { get; private set; }

        public static bool IsOpen
        {
            get { return Instance != null && Instance.open; }
        }

        public static int NodeCount
        {
            get
            {
                EnsureRooms();
                return rooms.Length;
            }
        }

        public static string SelectedId
        {
            get
            {
                EnsureRooms();
                if (Instance == null || Instance.selected < 0 || Instance.selected >= rooms.Length)
                {
                    return null;
                }

                return rooms[Instance.selected].Id;
            }
        }

        /// <summary>Открыть карту для смоук-тестов/скриншотов (без проверок игрового состояния).</summary>
        public static bool OpenForTest()
        {
            WorldMap map = EnsureInstance();
            if (map == null)
            {
                return false;
            }

            map.Open();
            // Скриншотам не нужен fade-in: показываем кадр сразу.
            map.reveal = 1f;
            if (map.group != null)
            {
                map.group.alpha = 1f;
            }

            if (map.planRoot != null)
            {
                map.planRoot.localScale = Vector3.one;
            }

            map.FitContent();
            map.Animate(2f);
            if (map.group != null)
            {
                map.group.ignoreParentGroups = true;
                map.group.alpha = 1f;
            }

            Canvas.ForceUpdateCanvases();
            return map.open;
        }

        public static void CloseForTest()
        {
            if (Instance != null)
            {
                Instance.Close();
            }
        }

        /// <summary>Выбрать комнату по id (tutorial/foyer/opera/circus/trial/workshop/ice/corridor/cabinet).</summary>
        public static bool SelectForTest(string id)
        {
            WorldMap map = EnsureInstance();
            if (map == null)
            {
                return false;
            }

            int index = IndexOf(id);
            if (index < 0)
            {
                return false;
            }

            map.selected = index;
            map.detailsOpen = false;
            if (map.open)
            {
                map.RefreshNodeVisuals();
                map.RefreshInfo();
            }

            return true;
        }

        // ------------------------------------------------------------------ Содержимое карты

        sealed class Room
        {
            public string Id;
            public string ActKey;
            public Vector2 Pos;
            public string BossKey;          // null — босса в комнате нет
            public Func<bool> BossDown;     // флаг «босс повержен»
            public Func<bool> SecretDown;   // флаг «секрет найден»
            public Func<bool> RelicDown;    // флаг «реликвия получена»
            public Func<bool> ClearedDown;  // флаг «испытание пройдено»

            public string NameKey
            {
                get { return "map.room." + Id + ".name"; }
            }

            public string DescKey
            {
                get { return "map.room." + Id + ".desc"; }
            }

            public string NextKey
            {
                get { return "map.room." + Id + ".next"; }
            }

            public string MoreKey
            {
                get { return "map.room." + Id + ".more"; }
            }
        }

        readonly struct Link
        {
            public readonly int A;
            public readonly int B;

            public Link(int a, int b)
            {
                A = a;
                B = b;
            }
        }

        static Room[] rooms;
        static Link[] links;

        static readonly string[] ActKeys = { "map.act1", "map.act2", "map.act3" };

        const int BossTotal = 6;
        const int SecretTotal = 4;
        const int RelicTotal = 3;

        // Раскладка плана в координатах RectTransform плана (центр = 0,0).
        const float MarkerOffsetY = 52f;
        const float PlanWidth = 1100f;
        const float PlanHeight = 780f;
        const float PlanCenterX = -330f;
        const float PlanCenterY = -10f;
        const float InfoWidth = 620f;
        const float InfoHeight = 780f;
        const float InfoCenterX = 560f;
        const float PanelHeight = 88f;
        const float BottomPanelsY = -452f;

        static void EnsureRooms()
        {
            if (rooms != null)
            {
                return;
            }

            rooms = new[]
            {
                new Room
                {
                    Id = "tutorial",
                    ActKey = "map.act1",
                    Pos = new Vector2(-430f, -240f)
                },
                new Room
                {
                    Id = "foyer",
                    ActKey = "map.act1",
                    Pos = new Vector2(-200f, -40f),
                    BossKey = "boss.usher",
                    BossDown = () => GameSession.BossDefeated,
                    SecretDown = () => GameSession.Box13Found
                },
                new Room
                {
                    Id = "opera",
                    ActKey = "map.act1",
                    Pos = new Vector2(-430f, 190f),
                    BossKey = "boss.richter",
                    BossDown = () => GameSession.RichterDefeated,
                    SecretDown = () => GameSession.OperaSecretFound,
                    RelicDown = () => GameSession.RelicMonocle
                },
                new Room
                {
                    Id = "circus",
                    ActKey = "map.act1",
                    Pos = new Vector2(-120f, 195f),
                    BossKey = "boss.bonnie",
                    BossDown = () => GameSession.BonnieDefeated,
                    SecretDown = () => GameSession.CircusSecretFound,
                    RelicDown = () => GameSession.RelicTicket
                },
                new Room
                {
                    Id = "trial",
                    ActKey = "map.act1",
                    Pos = new Vector2(30f, -180f),
                    ClearedDown = () => GameSession.TrialCleared
                },
                new Room
                {
                    Id = "workshop",
                    ActKey = "map.act2",
                    Pos = new Vector2(215f, 55f),
                    BossKey = "boss.puppeteer",
                    BossDown = () => GameSession.PuppeteerDefeated
                },
                // Акт III может быть ещё не влит: флаги читаем через безопасный reflect-хелпер.
                new Room
                {
                    Id = "ice",
                    ActKey = "map.act3",
                    Pos = new Vector2(430f, 220f),
                    BossKey = "boss.black",
                    BossDown = () => SessionBool("BlackDefeated"),
                    SecretDown = null,
                    RelicDown = () => SessionBool("RelicGlasses")
                },
                new Room
                {
                    Id = "corridor",
                    ActKey = "map.act3",
                    Pos = new Vector2(430f, 50f)
                },
                new Room
                {
                    Id = "cabinet",
                    ActKey = "map.act3",
                    Pos = new Vector2(430f, -180f),
                    BossKey = "boss.director",
                    BossDown = () => SessionBool("DirectorDefeated")
                }
            };

            links = new[]
            {
                new Link(0, 1), // Склад -> Фойе
                new Link(1, 2), // Фойе -> Опера
                new Link(1, 3), // Фойе -> Цирк
                new Link(1, 4), // Фойе -> Испытание
                new Link(1, 5), // Фойе -> Мастерская
                new Link(5, 6), // Мастерская -> Ледовый дворец
                new Link(6, 7), // Ледовый дворец -> Коридор Возвращения
                new Link(7, 8)  // Коридор Возвращения -> Кабинет
            };
        }

        // ------------------------------------------------------------------ Безопасное чтение флагов Акта III

        static readonly Dictionary<string, FieldInfo> sessionFields = new Dictionary<string, FieldInfo>();

        /// <summary>
        /// Читает статическое bool-поле GameSession по имени. Нужен, пока act3-агент не влил
        /// BlackDefeated/DirectorDefeated/RelicGlasses: карта компилируется и работает до интеграции.
        /// </summary>
        static bool SessionBool(string fieldName)
        {
            FieldInfo field;
            if (!sessionFields.TryGetValue(fieldName, out field))
            {
                field = typeof(GameSession).GetField(fieldName, BindingFlags.Public | BindingFlags.Static);
                if (field != null && field.FieldType != typeof(bool))
                {
                    field = null;
                }

                sessionFields[fieldName] = field;
            }

            if (field == null)
            {
                return false;
            }

            try
            {
                return (bool)field.GetValue(null);
            }
            catch (Exception)
            {
                return false;
            }
        }

        // ------------------------------------------------------------------ Процедурные спрайты

        static Sprite discSprite;
        static Sprite ringSprite;

        /// <summary>Процедурный кружок (антиалиасинг по краю) — восковые печати боссов.</summary>
        static Sprite DiscSprite
        {
            get
            {
                if (discSprite != null)
                {
                    return discSprite;
                }

                discSprite = MakeRadialSprite(64, false);
                return discSprite;
            }
        }

        /// <summary>Процедурное кольцо — пульс текущей комнаты.</summary>
        static Sprite RingSprite
        {
            get
            {
                if (ringSprite != null)
                {
                    return ringSprite;
                }

                ringSprite = MakeRadialSprite(96, true);
                return ringSprite;
            }
        }

        static Sprite MakeRadialSprite(int size, bool ring)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.name = ring ? "worldmap_ring" : "worldmap_disc";
            var pixels = new Color32[size * size];
            float center = (size - 1) * 0.5f;
            float outer = size * 0.5f - 1f;
            float inner = outer - Mathf.Max(3f, size * 0.06f);
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dx = x - center;
                    float dy = y - center;
                    float d = Mathf.Sqrt(dx * dx + dy * dy);
                    float a = ring
                        ? Mathf.Clamp01(outer - d) * Mathf.Clamp01(d - inner)
                        : Mathf.Clamp01(outer - d);
                    pixels[y * size + x] = new Color32(255, 255, 255, (byte)(a * 255f));
                }
            }

            tex.SetPixels32(pixels);
            tex.Apply();
            tex.filterMode = FilterMode.Bilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            Sprite sprite = Sprite.Create(tex, new Rect(0f, 0f, size, size), P.Center, 64f, 0,
                SpriteMeshType.FullRect);
            sprite.name = tex.name;
            return sprite;
        }

        // ------------------------------------------------------------------ Вью-модель комнаты

        sealed class NodeView
        {
            public Room Room;
            public int Index;
            public RectTransform Root;
            public RectTransform Marker;
            public Image Glow;
            public Image Ring;
            public Image Frame;
            public Image Core;
            public Image Dot;
            public Image SealOuter;
            public Image SealWax;
            public Image SealCrossA;
            public Image SealCrossB;
            public Image SecretOuter;
            public Image SecretInner;
            public Image[] Brackets;
            public TMP_Text Label;
            public TMP_Text Sub;
        }

        // ------------------------------------------------------------------ Состояние

        Canvas canvas;
        CanvasGroup group;
        RectTransform canvasRoot;
        RectTransform contentRoot;
        RectTransform planRoot;
        RectTransform infoRoot;
        TMP_FontAsset font;

        NodeView[] nodeViews;
        Image[] linkBases;
        Image[] linkCores;
        Image[] linkBeads;
        TMP_Text[] actLabels;
        TMP_Text titleText;
        TMP_Text subtitleText;

        TMP_Text infoAct;
        TMP_Text infoName;
        TMP_Text infoStatus;
        TMP_Text infoCaptionDesc;
        TMP_Text infoDesc;
        TMP_Text infoCaptionNext;
        TMP_Text infoNext;
        TMP_Text infoRows;
        TMP_Text infoCaptionMore;
        TMP_Text infoMore;
        TMP_Text infoHint;

        TMP_Text legendTitle;
        readonly TMP_Text[] legendLabels = new TMP_Text[5];
        TMP_Text statsTitle;
        TMP_Text statsLineA;
        TMP_Text statsLineB;
        TMP_Text controlsHint;

        bool open;
        bool built;
        float reveal;
        bool builtRu;
        int selected = -1;
        int hover = -1;
        bool detailsOpen;

        bool savedSuspended;
        float savedTimeScale;
        string openedLevel = "";
        int openedFrame = -1;

        // ------------------------------------------------------------------ Жизненный цикл

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Instance = null;
            rooms = null;
            links = null;
            sessionFields.Clear();
            discSprite = null;
            ringSprite = null;
        }

        /// <summary>Создаётся из Hud.Create; повторный вызов безопасен (вернёт существующую карту).</summary>
        public static WorldMap Create(Transform parent)
        {
            if (Instance != null)
            {
                if (parent != null && Instance.transform.parent != parent)
                {
                    Instance.transform.SetParent(parent, false);
                }

                return Instance;
            }

            var go = new GameObject("~WorldMap");
            if (parent != null)
            {
                go.transform.SetParent(parent, false);
            }

            var map = go.AddComponent<WorldMap>();
            map.Init();
            return map;
        }

        /// <summary>Ленивое создание объекта (для автотестов, если HUD ещё не собрался).</summary>
        static WorldMap EnsureInstance()
        {
            if (Instance != null)
            {
                return Instance;
            }

            var go = new GameObject("~WorldMap");
            var map = go.AddComponent<WorldMap>();
            map.Init();
            return Instance;
        }

        void Init()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            EnsureRooms();

            try
            {
                font = TMP_Settings.defaultFontAsset;
            }
            catch (Exception)
            {
                font = null;
            }

            try
            {
                BuildCanvas();
                BuildBackdrop();
                BuildHeader();
                BuildPlan();
                BuildInfoPanel();
                BuildLegend();
                BuildStats();
                BuildControls();
                built = true;
                canvas.gameObject.SetActive(false);
            }
            catch (Exception e)
            {
                Debug.LogError("[WorldMap] Не удалось собрать карту: " + e);
                built = false;
                if (canvas != null)
                {
                    canvas.gameObject.SetActive(false);
                }
            }
        }

        void OnDestroy()
        {
            if (Instance != this)
            {
                return;
            }

            if (open)
            {
                open = false;
                TimeFx.Suspended = savedSuspended;
                Time.timeScale = savedSuspended ? savedTimeScale : 1f;
                GameAudio.DuckMusic(1f, 0f, 0.2f);
            }

            Instance = null;
        }

        // ------------------------------------------------------------------ Открытие/закрытие

        /// <summary>Заморозить игру и показать карту. Обычный путь — M через Update, но можно и из паузы.</summary>
        public void Open()
        {
            if (!built || canvas == null || open)
            {
                return;
            }

            open = true;
            savedSuspended = TimeFx.Suspended;
            savedTimeScale = Time.timeScale;
            TimeFx.Suspended = true;
            Time.timeScale = 0f;

            openedLevel = GameSession.CurrentLevel;
            openedFrame = Time.frameCount;
            detailsOpen = false;
            hover = -1;
            reveal = 0f;
            int current = CurrentRoomIndex();
            selected = current >= 0 ? current : 0;

            canvas.gameObject.SetActive(true);
            group.alpha = 0f;
            FitContent();
            if (planRoot != null)
            {
                planRoot.localScale = new Vector3(0.985f, 0.985f, 1f);
            }

            RefreshAll();
            GameAudio.Play(Sfx.UiClick, 0.5f);
            GameAudio.DuckMusic(0.62f, 0f, 0.3f);
        }

        public void Close()
        {
            if (!open)
            {
                return;
            }

            open = false;
            if (canvas != null)
            {
                canvas.gameObject.SetActive(false);
            }

            // Возвращаем время: пауза могла уже быть снята перед открытием карты.
            float restore = savedSuspended ? savedTimeScale : (savedTimeScale > 0.0001f ? savedTimeScale : 1f);
            TimeFx.Suspended = savedSuspended;
            Time.timeScale = restore;
            GameAudio.Play(Sfx.UiClick, 0.3f);
            GameAudio.DuckMusic(1f, 0f, 0.25f);
        }

        /// <summary>Можно ли сейчас открыть карту (не в смерти/кат-сцене/магазине/меню/паузе).</summary>
        static bool CanOpen()
        {
            GameContext ctx = Game.Ctx;
            if (ctx == null || ctx.Player == null)
            {
                return false;
            }

            if (ctx.Player.IsDead || GameSession.IsDead)
            {
                return false;
            }

            if (CutsceneDirector.IsPlaying)
            {
                return false;
            }

            if (ShopUI.IsOpen || KrisMenu.IsOpen || LorePanel.IsOpen)
            {
                return false;
            }

            if (ctx.Pause != null && ctx.Pause.Paused)
            {
                return false;
            }

            // Пауза/магазин/книга/кат-сцена уже держат время — не перетираем их заморозку.
            if (TimeFx.Suspended)
            {
                return false;
            }

            return true;
        }

        // ------------------------------------------------------------------ Обновление

        void Update()
        {
            if (!built || canvas == null)
            {
                return;
            }

            float dt = Time.unscaledDeltaTime;

            if (!open)
            {
                if (CanOpen() && GameInput.MapPressed)
                {
                    Open();
                }

                return;
            }

            Animate(dt);

            if (L.Ru != builtRu)
            {
                RefreshAll();
            }

            // Страховки: уровень сменился или герой погиб — снимаем заморозку, иначе игра залипнет.
            if (!string.Equals(GameSession.CurrentLevel, openedLevel, StringComparison.Ordinal))
            {
                Close();
                return;
            }

            if (Game.Ctx != null && Game.Ctx.Player != null && Game.Ctx.Player.IsDead)
            {
                Close();
                return;
            }

            // Если поверх карты внезапно началась кат-сцена/пауза — не перекрываем их.
            if (CutsceneDirector.IsPlaying)
            {
                Close();
                return;
            }

            if (Game.Ctx != null && Game.Ctx.Pause != null && Game.Ctx.Pause.Paused)
            {
                Close();
                return;
            }

            // Кадр открытия: не обрабатываем «эхо» нажатия (E/Enter из меню паузы и т.п.).
            if (Time.frameCount == openedFrame)
            {
                return;
            }

            if (GameInput.MapPressed)
            {
                Close();
                return;
            }

            if (GameInput.ConsumePausePressed())
            {
                Close();
                return;
            }

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[Key.B].wasPressedThisFrame)
            {
                Close();
                return;
            }

            Gamepad gamepad = Gamepad.current;
            if (gamepad != null && gamepad.buttonEast.wasPressedThisFrame)
            {
                Close();
                return;
            }

            HandleNavigation(keyboard, gamepad);
        }

        /// <summary>Подгоняет весь контент под текущий логический размер Canvas, чтобы на 16:10/21:9 ничего не резалось.</summary>
        void FitContent()
        {
            if (contentRoot == null || canvasRoot == null)
            {
                return;
            }

            Vector2 size = canvasRoot.rect.size;
            if (size.x < 1f || size.y < 1f)
            {
                return;
            }

            float fit = Mathf.Min((size.x - 24f) / 1780f, (size.y - 24f) / 1046f);
            fit = Mathf.Clamp(fit, 0.55f, 1f);
            contentRoot.localScale = new Vector3(fit, fit, 1f);
        }

        void Animate(float dt)
        {
            reveal = Mathf.MoveTowards(reveal, 1f, dt * 6f);
            if (group != null)
            {
                group.alpha = reveal;
            }

            FitContent();

            if (planRoot != null)
            {
                float scale = Mathf.Lerp(0.985f, 1f, reveal);
                planRoot.localScale = new Vector3(scale, scale, 1f);
            }

            if (titleText != null)
            {
                Color c = Palette.Porcelain;
                c.a = 0.88f + 0.12f * Mathf.Sin(Time.unscaledTime * 1.4f);
                titleText.color = c;
            }

            int current = CurrentRoomIndex();
            if (current >= 0 && current < nodeViews.Length)
            {
                NodeView view = nodeViews[current];
                float pulse = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 3.4f);
                view.Glow.color = Palette.Amber.WithAlpha(0.16f + 0.16f * pulse);
                if (view.Marker != null)
                {
                    float markerScale = 1f + 0.035f * pulse;
                    view.Marker.localScale = new Vector3(markerScale, markerScale, 1f);
                }

                if (view.Ring != null)
                {
                    float ringPhase = Mathf.Repeat(Time.unscaledTime * 0.85f, 1f);
                    view.Ring.color = Palette.Amber.WithAlpha(0.5f * (1f - ringPhase));
                    float ringScale = 0.7f + ringPhase * 1.1f;
                    view.Ring.rectTransform.localScale = new Vector3(ringScale, ringScale, 1f);
                }

                if (view.Sub != null)
                {
                    view.Sub.color = Palette.Candle.WithAlpha(0.7f + 0.3f * pulse);
                }
            }

            if (selected >= 0 && selected < nodeViews.Length && nodeViews[selected] != null)
            {
                float breath = 0.55f + 0.35f * Mathf.Sin(Time.unscaledTime * 2.6f);
                Image[] brackets = nodeViews[selected].Brackets;
                for (int i = 0; i < brackets.Length; i++)
                {
                    if (brackets[i] != null)
                    {
                        brackets[i].color = Palette.Candle.WithAlpha(breath);
                    }
                }
            }
        }

        // ------------------------------------------------------------------ Ввод

        void HandleNavigation(Keyboard keyboard, Gamepad gamepad)
        {
            if (keyboard != null)
            {
                bool left = keyboard[Key.A].wasPressedThisFrame || keyboard[Key.LeftArrow].wasPressedThisFrame;
                bool right = keyboard[Key.D].wasPressedThisFrame || keyboard[Key.RightArrow].wasPressedThisFrame;
                bool up = keyboard[Key.W].wasPressedThisFrame || keyboard[Key.UpArrow].wasPressedThisFrame;
                bool down = keyboard[Key.S].wasPressedThisFrame || keyboard[Key.DownArrow].wasPressedThisFrame;

                if (left)
                {
                    MoveSelection(-1f, 0f);
                }
                else if (right)
                {
                    MoveSelection(1f, 0f);
                }
                else if (up)
                {
                    MoveSelection(0f, 1f);
                }
                else if (down)
                {
                    MoveSelection(0f, -1f);
                }

                bool accept = keyboard[Key.E].wasPressedThisFrame
                              || keyboard[Key.Enter].wasPressedThisFrame
                              || keyboard[Key.NumpadEnter].wasPressedThisFrame;
                if (accept)
                {
                    ToggleDetails();
                }
            }

            if (gamepad != null)
            {
                if (gamepad.dpad.left.wasPressedThisFrame)
                {
                    MoveSelection(-1f, 0f);
                }
                else if (gamepad.dpad.right.wasPressedThisFrame)
                {
                    MoveSelection(1f, 0f);
                }
                else if (gamepad.dpad.up.wasPressedThisFrame)
                {
                    MoveSelection(0f, 1f);
                }
                else if (gamepad.dpad.down.wasPressedThisFrame)
                {
                    MoveSelection(0f, -1f);
                }

                if (gamepad.buttonSouth.wasPressedThisFrame)
                {
                    ToggleDetails();
                }
            }

            Mouse mouse = Mouse.current;
            if (mouse == null || planRoot == null)
            {
                return;
            }

            Vector2 screen = mouse.position.ReadValue();
            Vector2 local;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(planRoot, screen, null, out local))
            {
                return;
            }

            int hovered = FindNodeAt(local);
            if (hovered != hover)
            {
                hover = hovered;
                RefreshNodeVisuals();
            }

            if (mouse.leftButton.wasPressedThisFrame && hovered >= 0)
            {
                if (hovered == selected)
                {
                    ToggleDetails();
                }
                else
                {
                    ChangeSelection(hovered);
                }
            }
        }

        /// <summary>Направленный выбор: ближайший ромб в сторону нажатия (как в 3D-меню).</summary>
        void MoveSelection(float dx, float dy)
        {
            if (selected < 0 || selected >= rooms.Length)
            {
                ChangeSelection(0);
                return;
            }

            Vector2 dir = new Vector2(dx, dy);
            Vector2 origin = rooms[selected].Pos;
            int best = -1;
            float bestScore = float.MaxValue;
            for (int i = 0; i < rooms.Length; i++)
            {
                if (i == selected)
                {
                    continue;
                }

                Vector2 delta = rooms[i].Pos - origin;
                float along = Vector2.Dot(delta, dir);
                if (along < 30f)
                {
                    continue;
                }

                float align = Vector2.Dot(delta.normalized, dir);
                float score = delta.magnitude * (1f + 2f * (1f - align));
                if (score < bestScore)
                {
                    bestScore = score;
                    best = i;
                }
            }

            if (best >= 0)
            {
                ChangeSelection(best);
            }
        }

        void ChangeSelection(int index)
        {
            if (index < 0 || index >= rooms.Length || index == selected)
            {
                return;
            }

            selected = index;
            detailsOpen = false;
            RefreshNodeVisuals();
            RefreshInfo();
            GameAudio.Play(Sfx.UiClick, 0.35f);
        }

        void ToggleDetails()
        {
            if (selected < 0 || !IsVisited(selected))
            {
                return;
            }

            detailsOpen = !detailsOpen;
            RefreshInfo();
            GameAudio.Play(Sfx.UiClick, 0.3f);
        }

        int FindNodeAt(Vector2 local)
        {
            for (int i = 0; i < rooms.Length; i++)
            {
                Vector2 marker = rooms[i].Pos + new Vector2(0f, MarkerOffsetY);
                if ((local - marker).sqrMagnitude <= 60f * 60f)
                {
                    return i;
                }
            }

            return -1;
        }

        // ------------------------------------------------------------------ Данные прогресса

        static int IndexOf(string id)
        {
            EnsureRooms();
            if (string.IsNullOrEmpty(id))
            {
                return -1;
            }

            for (int i = 0; i < rooms.Length; i++)
            {
                if (string.Equals(rooms[i].Id, id, StringComparison.OrdinalIgnoreCase))
                {
                    return i;
                }
            }

            return -1;
        }

        static int CurrentRoomIndex()
        {
            EnsureRooms();
            int index = IndexOf(GameSession.CurrentLevel);
            if (index >= 0)
            {
                return index;
            }

            // Арена Администратора открывается из Фойе и на плане отдельной комнатой не значится.
            if (GameSession.CurrentLevel == "arena")
            {
                return IndexOf("foyer");
            }

            return -1;
        }

        static bool IsVisited(int index)
        {
            if (index < 0 || index >= rooms.Length)
            {
                return false;
            }

            if (index == CurrentRoomIndex())
            {
                return true;
            }

            return GameSession.VisitedLevels.Contains(rooms[index].Id);
        }

        static int CountBosses()
        {
            EnsureRooms();
            int count = 0;
            for (int i = 0; i < rooms.Length; i++)
            {
                if (rooms[i].BossDown != null && rooms[i].BossDown())
                {
                    count++;
                }
            }

            return count;
        }

        static int CountSecrets()
        {
            int count = 0;
            if (GameSession.Box13Found) count++;
            if (GameSession.OperaSecretFound) count++;
            if (GameSession.CircusSecretFound) count++;
            if (GameSession.ShadowDefeated) count++;
            return count;
        }

        static int CountRelics()
        {
            int count = 0;
            if (GameSession.RelicMonocle) count++;
            if (GameSession.RelicTicket) count++;
            if (SessionBool("RelicGlasses")) count++;
            return count;
        }

        static Color ActColor(string actKey)
        {
            if (actKey == "map.act2")
            {
                return Palette.Moss;
            }

            if (actKey == "map.act3")
            {
                return Palette.Teal;
            }

            return Palette.Wine;
        }

        // ------------------------------------------------------------------ Обновление содержимого

        void RefreshAll()
        {
            RefreshLabels();
            RefreshStats();
            RefreshNodeVisuals();
            RefreshInfo();
            builtRu = L.Ru;
        }

        void RefreshLabels()
        {
            if (titleText != null)
            {
                titleText.text = L.T("map.title");
            }

            if (subtitleText != null)
            {
                subtitleText.text = L.T("map.subtitle");
            }

            if (actLabels != null)
            {
                for (int i = 0; i < actLabels.Length && i < ActKeys.Length; i++)
                {
                    if (actLabels[i] != null)
                    {
                        actLabels[i].text = L.T(ActKeys[i]);
                    }
                }
            }

            if (nodeViews != null)
            {
                for (int i = 0; i < nodeViews.Length; i++)
                {
                    NodeView view = nodeViews[i];
                    if (view == null || view.Label == null)
                    {
                        continue;
                    }

                    view.Label.text = L.T(view.Room.NameKey);
                }
            }

            if (legendTitle != null)
            {
                legendTitle.text = L.T("map.legend.title");
            }

            string[] legendKeys = { "map.legend.current", "map.legend.boss", "map.legend.secret", "map.legend.unknown", "map.legend.path" };
            for (int i = 0; i < legendLabels.Length && i < legendKeys.Length; i++)
            {
                if (legendLabels[i] != null)
                {
                    legendLabels[i].text = L.T(legendKeys[i]);
                }
            }

            if (statsTitle != null)
            {
                statsTitle.text = L.T("map.stats.title");
            }

            if (controlsHint != null)
            {
                controlsHint.text = L.T("map.hint.controls");
            }

            // Подписи внутри панели комнаты тоже зависят от языка.
            if (infoCaptionDesc != null)
            {
                infoCaptionDesc.text = L.T("map.info.description");
            }

            if (infoCaptionNext != null)
            {
                infoCaptionNext.text = L.T("map.info.next");
            }

            if (infoCaptionMore != null)
            {
                infoCaptionMore.text = L.T("map.info.details");
            }
        }

        void RefreshStats()
        {
            if (statsLineA != null)
            {
                statsLineA.text = L.T("map.stats.bosses", CountBosses(), BossTotal)
                                  + " · " + L.T("map.stats.secrets", CountSecrets(), SecretTotal)
                                  + " · " + L.T("map.stats.relics", CountRelics(), RelicTotal);
            }

            if (statsLineB != null)
            {
                statsLineB.text = L.T("map.stats.deaths", GameSession.Deaths)
                                  + " · " + L.T("map.stats.souls", GameSession.Souls);
            }
        }

        void RefreshNodeVisuals()
        {
            if (nodeViews == null)
            {
                return;
            }

            int current = CurrentRoomIndex();
            for (int i = 0; i < nodeViews.Length; i++)
            {
                NodeView view = nodeViews[i];
                if (view == null)
                {
                    continue;
                }

                Room room = view.Room;
                bool isCurrent = i == current;
                bool visited = IsVisited(i);
                bool isSelected = i == selected;
                bool isHovered = i == hover;
                Color act = ActColor(room.ActKey);

                Color frameColor;
                if (isCurrent)
                {
                    frameColor = Palette.Amber;
                }
                else if (isSelected)
                {
                    frameColor = Palette.Candle;
                }
                else if (isHovered && visited)
                {
                    frameColor = Palette.Porcelain.WithAlpha(0.9f);
                }
                else if (visited)
                {
                    frameColor = Palette.Gold.WithAlpha(0.85f);
                }
                else
                {
                    frameColor = Palette.Slate.WithAlpha(0.6f);
                }

                Color coreColor;
                if (isCurrent)
                {
                    coreColor = Palette.Amber.Mul(0.62f);
                }
                else if (visited)
                {
                    coreColor = act.Mul(isSelected ? 1.35f : 1f);
                }
                else
                {
                    coreColor = Palette.Ink.WithAlpha(0.92f);
                }

                view.Frame.color = frameColor;
                view.Core.color = coreColor;
                view.Dot.color = isCurrent ? Palette.Candle : visited ? Palette.Porcelain : Palette.Slate;
                view.Glow.color = isCurrent
                    ? Palette.Amber.WithAlpha(0.25f)
                    : isSelected ? Palette.Amber.WithAlpha(0.1f) : Palette.Amber.WithAlpha(0f);

                if (!isCurrent)
                {
                    if (view.Marker != null)
                    {
                        view.Marker.localScale = Vector3.one;
                    }

                    if (view.Ring != null)
                    {
                        view.Ring.color = Palette.Amber.WithAlpha(0f);
                        view.Ring.rectTransform.localScale = Vector3.one;
                    }
                }

                if (view.Label != null)
                {
                    view.Label.color = isCurrent
                        ? Palette.Candle
                        : visited ? Palette.Bone : Palette.Bone.WithAlpha(0.4f);
                }

                if (view.Sub != null)
                {
                    view.Sub.text = NodeStatusText(i, visited, isCurrent);
                    view.Sub.color = isCurrent
                        ? Palette.Candle
                        : visited ? Palette.Gold.WithAlpha(0.9f) : Palette.Bone.WithAlpha(0.3f);
                }

                bool hasBoss = !string.IsNullOrEmpty(room.BossKey);
                bool bossDown = hasBoss && room.BossDown != null && room.BossDown();
                bool showSeal = visited && hasBoss;
                view.SealOuter.gameObject.SetActive(showSeal);
                view.SealWax.gameObject.SetActive(showSeal);
                view.SealCrossA.gameObject.SetActive(showSeal);
                view.SealCrossB.gameObject.SetActive(showSeal);
                if (showSeal)
                {
                    view.SealOuter.color = bossDown ? Palette.Gold : Palette.Slate.WithAlpha(0.7f);
                    view.SealWax.color = bossDown ? Palette.Wine : Palette.Ink.WithAlpha(0.9f);
                    Color cross = bossDown ? Palette.Porcelain : Palette.Bone.WithAlpha(0.25f);
                    view.SealCrossA.color = cross;
                    view.SealCrossB.color = cross;
                }

                bool showSecret = visited && room.SecretDown != null && room.SecretDown();
                view.SecretOuter.gameObject.SetActive(showSecret);
                view.SecretInner.gameObject.SetActive(showSecret);

                if (view.Brackets != null)
                {
                    bool showBrackets = isSelected && built;
                    for (int b = 0; b < view.Brackets.Length; b++)
                    {
                        if (view.Brackets[b] != null)
                        {
                            view.Brackets[b].gameObject.SetActive(showBrackets);
                        }
                    }
                }
            }

            RefreshLinks(current);
        }

        string NodeStatusText(int index, bool visited, bool isCurrent)
        {
            if (isCurrent)
            {
                return L.T("map.status.current");
            }

            if (!visited)
            {
                return "";
            }

            Room room = rooms[index];
            if (room.BossDown != null && room.BossDown())
            {
                return L.T("map.status.boss_down");
            }

            if (room.SecretDown != null && room.SecretDown())
            {
                return L.T("map.status.secret");
            }

            if (room.ClearedDown != null && room.ClearedDown())
            {
                return L.T("map.status.trial_cleared");
            }

            if (!string.IsNullOrEmpty(room.BossKey))
            {
                return L.T("map.status.boss_waiting");
            }

            return "";
        }

        void RefreshLinks(int current)
        {
            if (linkCores == null)
            {
                return;
            }

            for (int i = 0; i < links.Length; i++)
            {
                int a = links[i].A;
                int b = links[i].B;
                bool visitedA = IsVisited(a);
                bool visitedB = IsVisited(b);
                bool adjacentToCurrent = a == current || b == current;

                Color color;
                if (adjacentToCurrent)
                {
                    color = Palette.Amber.WithAlpha(0.6f);
                }
                else if (visitedA && visitedB)
                {
                    color = Palette.Gold.WithAlpha(0.42f);
                }
                else if (visitedA || visitedB)
                {
                    color = Palette.Gold.WithAlpha(0.22f);
                }
                else
                {
                    color = Palette.Bone.WithAlpha(0.1f);
                }

                if (linkCores[i] != null)
                {
                    linkCores[i].color = color;
                }

                if (linkBeads[i] != null)
                {
                    linkBeads[i].color = color;
                }
            }
        }

        void RefreshInfo()
        {
            if (infoName == null)
            {
                return;
            }

            EnsureRooms();
            int index = Mathf.Clamp(selected, 0, rooms.Length - 1);
            Room room = rooms[index];
            int current = CurrentRoomIndex();
            bool isCurrent = index == current;
            bool visited = IsVisited(index);

            infoAct.text = L.T(room.ActKey);
            infoName.text = L.T(room.NameKey);
            infoStatus.text = isCurrent
                ? L.T("map.status.current")
                : visited ? L.T("map.status.visited") : L.T("map.status.unknown");
            infoStatus.color = isCurrent ? Palette.Amber : visited ? Palette.Bone : Palette.Bone.WithAlpha(0.4f);

            if (!visited)
            {
                infoDesc.text = L.T("map.info.unknown");
                infoNext.text = L.T("map.info.unknown_next");
                infoRows.text = string.Empty;
                infoCaptionMore.gameObject.SetActive(false);
                infoMore.gameObject.SetActive(false);
                infoHint.text = string.Empty;
                return;
            }

            infoDesc.text = L.T(room.DescKey);
            infoNext.text = L.T(room.NextKey);
            infoCaptionMore.gameObject.SetActive(true);
            infoMore.gameObject.SetActive(detailsOpen);
            infoMore.text = detailsOpen ? L.T(room.MoreKey) : string.Empty;
            infoHint.text = detailsOpen ? string.Empty : L.T("map.info.details_hint");

            infoRows.text = string.Empty;

            if (!string.IsNullOrEmpty(room.BossKey))
            {
                bool down = room.BossDown != null && room.BossDown();
                AppendStatusRow(L.T("map.info.boss") + ": " + L.T(room.BossKey) + " — "
                                + L.T(down ? "map.state.down" : "map.state.waiting"));
            }

            if (room.RelicDown != null)
            {
                bool found = room.RelicDown();
                AppendStatusRow(L.T("map.info.relic") + ": "
                                + L.T(found ? "map.state.found" : "map.state.not_found"));
            }

            if (room.SecretDown != null)
            {
                bool found = room.SecretDown();
                AppendStatusRow(L.T("map.info.secret") + ": "
                                + L.T(found ? "map.state.found" : "map.state.not_found"));
            }

            if (room.ClearedDown != null)
            {
                bool cleared = room.ClearedDown();
                AppendStatusRow(L.T("map.info.trial") + ": "
                                + L.T(cleared ? "map.state.cleared" : "map.state.not_cleared"));
            }
        }

        void AppendStatusRow(string text)
        {
            if (infoRows.text.Length > 0)
            {
                infoRows.text += "\n";
            }

            infoRows.text += "• " + text;
        }

        // ------------------------------------------------------------------ Построение: каркас

        void BuildCanvas()
        {
            var canvasGo = new GameObject("WorldMapCanvas", typeof(Canvas), typeof(CanvasScaler), typeof(CanvasGroup));
            canvasGo.transform.SetParent(transform, false);
            canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 160;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            group = canvasGo.GetComponent<CanvasGroup>();
            group.alpha = 0f;
            group.interactable = false;
            group.blocksRaycasts = true;

            canvasRoot = canvasGo.GetComponent<RectTransform>();

            // Контент масштабируется целиком, чтобы не обрезаться на нестандартных пропорциях экрана.
            contentRoot = NewRect("Content", canvasRoot);
            Stretch(contentRoot);
        }

        void BuildBackdrop()
        {
            Image back = NewImage("Backdrop", canvasRoot, new Color(0.016f, 0.018f, 0.026f, 1f));
            back.sprite = null;
            back.rectTransform.SetAsFirstSibling();
            Stretch(back.rectTransform);

            // Тёплый свет софита сверху.
            Image topGlow = NewImage("TopGlow", canvasRoot, Palette.Amber.WithAlpha(0.05f), Art.Glow);
            Place(topGlow.rectTransform, new Vector2(0f, 560f), new Vector2(2300f, 900f));

            // Затемнение по краям (виньетка из мягких чёрных пятен).
            AddVignette(new Vector2(-980f, 0f), new Vector2(520f, 1700f), 0.55f);
            AddVignette(new Vector2(980f, 0f), new Vector2(520f, 1700f), 0.55f);
            AddVignette(new Vector2(0f, -640f), new Vector2(2700f, 720f), 0.5f);
            AddVignette(new Vector2(0f, 660f), new Vector2(2700f, 620f), 0.32f);

            // Театральные кулисы по краям экрана.
            Image leftCurtain = NewImage("CurtainL", canvasRoot, Palette.Wine.WithAlpha(0.2f));
            AnchoredStrip(leftCurtain.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 1f), 20f, 40f);

            Image rightCurtain = NewImage("CurtainR", canvasRoot, Palette.Wine.WithAlpha(0.2f));
            AnchoredStrip(rightCurtain.rectTransform, new Vector2(1f, 0f), new Vector2(1f, 1f), -20f, 40f);

            Image leftFold = NewImage("CurtainFoldL", canvasRoot, Palette.Wine.WithAlpha(0.35f));
            AnchoredStrip(leftFold.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 1f), 38f, 2f);

            Image rightFold = NewImage("CurtainFoldR", canvasRoot, Palette.Wine.WithAlpha(0.35f));
            AnchoredStrip(rightFold.rectTransform, new Vector2(1f, 0f), new Vector2(1f, 1f), -38f, 2f);

            // Рама всего экрана (привязана к краям, поэтому не режется на других пропорциях).
            ScreenFrame(30f, 28f, 2f, Palette.Gold.WithAlpha(0.3f));
            ScreenFrame(38f, 36f, 1f, Palette.Gold.WithAlpha(0.1f));
            AnchorDiamond(new Vector2(0f, 1f), new Vector2(30f, -28f), 14f, Palette.Gold.WithAlpha(0.8f));
            AnchorDiamond(new Vector2(1f, 1f), new Vector2(-30f, -28f), 14f, Palette.Gold.WithAlpha(0.8f));
            AnchorDiamond(new Vector2(0f, 0f), new Vector2(30f, 28f), 14f, Palette.Gold.WithAlpha(0.8f));
            AnchorDiamond(new Vector2(1f, 0f), new Vector2(-30f, 28f), 14f, Palette.Gold.WithAlpha(0.8f));
        }

        void ScreenFrame(float insetX, float insetY, float thickness, Color color)
        {
            Image top = NewImage("FrameTop", canvasRoot, color);
            RectTransform topRt = top.rectTransform;
            topRt.anchorMin = new Vector2(0f, 1f);
            topRt.anchorMax = new Vector2(1f, 1f);
            topRt.pivot = new Vector2(0.5f, 1f);
            topRt.anchoredPosition = new Vector2(0f, -insetY);
            topRt.sizeDelta = new Vector2(-2f * insetX, thickness);

            Image bottom = NewImage("FrameBottom", canvasRoot, color);
            RectTransform bottomRt = bottom.rectTransform;
            bottomRt.anchorMin = new Vector2(0f, 0f);
            bottomRt.anchorMax = new Vector2(1f, 0f);
            bottomRt.pivot = new Vector2(0.5f, 0f);
            bottomRt.anchoredPosition = new Vector2(0f, insetY);
            bottomRt.sizeDelta = new Vector2(-2f * insetX, thickness);

            Image left = NewImage("FrameLeft", canvasRoot, color);
            RectTransform leftRt = left.rectTransform;
            leftRt.anchorMin = new Vector2(0f, 0f);
            leftRt.anchorMax = new Vector2(0f, 1f);
            leftRt.pivot = new Vector2(0f, 0.5f);
            leftRt.anchoredPosition = new Vector2(insetX, 0f);
            leftRt.sizeDelta = new Vector2(thickness, -2f * insetY);

            Image right = NewImage("FrameRight", canvasRoot, color);
            RectTransform rightRt = right.rectTransform;
            rightRt.anchorMin = new Vector2(1f, 0f);
            rightRt.anchorMax = new Vector2(1f, 1f);
            rightRt.pivot = new Vector2(1f, 0.5f);
            rightRt.anchoredPosition = new Vector2(-insetX, 0f);
            rightRt.sizeDelta = new Vector2(thickness, -2f * insetY);
        }

        void AnchorDiamond(Vector2 anchor, Vector2 offset, float size, Color color)
        {
            Image image = NewImage("CornerDiamond", canvasRoot, color);
            RectTransform rt = image.rectTransform;
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = offset;
            rt.sizeDelta = new Vector2(size, size);
            rt.localRotation = Quaternion.Euler(0f, 0f, 45f);
        }

        void AddVignette(Vector2 position, Vector2 size, float alpha)
        {
            Image image = NewImage("Vignette", canvasRoot, new Color(0f, 0f, 0f, alpha), Art.Glow);
            Place(image.rectTransform, position, size);
        }

        void BuildHeader()
        {
            titleText = NewText("Title", contentRoot, 54f, Palette.Porcelain, TextAlignmentOptions.Center);
            Place(titleText.rectTransform, new Vector2(0f, 478f), new Vector2(1300f, 64f));
            titleText.characterSpacing = 10f;
            titleText.text = L.T("map.title");

            subtitleText = NewText("Subtitle", contentRoot, 18f, Palette.Gold, TextAlignmentOptions.Center);
            Place(subtitleText.rectTransform, new Vector2(0f, 434f), new Vector2(1300f, 24f));
            subtitleText.characterSpacing = 5f;
            subtitleText.text = L.T("map.subtitle");

            Line(contentRoot, new Vector2(-620f, 478f), new Vector2(-255f, 478f), 2f, Palette.Gold.WithAlpha(0.45f));
            Line(contentRoot, new Vector2(255f, 478f), new Vector2(620f, 478f), 2f, Palette.Gold.WithAlpha(0.45f));
            Diamond(contentRoot, new Vector2(-248f, 478f), 10f, Palette.Gold.WithAlpha(0.85f));
            Diamond(contentRoot, new Vector2(248f, 478f), 10f, Palette.Gold.WithAlpha(0.85f));
            Line(contentRoot, new Vector2(-180f, 404f), new Vector2(-14f, 404f), 1f, Palette.Gold.WithAlpha(0.3f));
            Line(contentRoot, new Vector2(14f, 404f), new Vector2(180f, 404f), 1f, Palette.Gold.WithAlpha(0.3f));
            Diamond(contentRoot, new Vector2(0f, 404f), 9f, Palette.Gold.WithAlpha(0.6f));
        }

        // ------------------------------------------------------------------ Построение: план

        void BuildPlan()
        {
            planRoot = NewRect("Plan", contentRoot);
            Place(planRoot, new Vector2(PlanCenterX, PlanCenterY), new Vector2(PlanWidth, PlanHeight));

            Image sheet = NewImage("Sheet", planRoot, new Color(0.075f, 0.085f, 0.11f, 0.55f));
            Stretch(sheet.rectTransform);
            Frame(planRoot, Vector2.zero, new Vector2(PlanWidth, PlanHeight), Palette.Gold.WithAlpha(0.18f), 2f);
            Frame(planRoot, Vector2.zero, new Vector2(PlanWidth - 16f, PlanHeight - 16f), Palette.Gold.WithAlpha(0.07f), 1f);
            CornerDiamonds(planRoot, Vector2.zero, new Vector2(PlanWidth * 0.5f - 6f, PlanHeight * 0.5f - 6f), 12f,
                Palette.Gold.WithAlpha(0.55f));

            BuildPlanWatermarks();
            BuildActFrame(new Vector2(-205f, -10f), new Vector2(650f, 640f));
            BuildActFrame(new Vector2(215f, 55f), new Vector2(200f, 250f));
            BuildActFrame(new Vector2(430f, 30f), new Vector2(210f, 620f));
            BuildActHeader(0, new Vector2(-180f, 318f), 250f, 15f, 2f);
            BuildActHeader(1, new Vector2(215f, 180f), 196f, 13f, 1f);
            BuildActHeader(2, new Vector2(430f, 346f), 180f, 15f, 2f);

            BuildLinks();
            BuildNodes();
        }

        void BuildPlanWatermarks()
        {
            TMP_Text one = NewText("WatermarkI", planRoot, 180f, Palette.Gold.WithAlpha(0.055f), TextAlignmentOptions.Center);
            Place(one.rectTransform, new Vector2(-250f, -20f), new Vector2(320f, 340f));
            one.text = "I";

            TMP_Text two = NewText("WatermarkII", planRoot, 140f, Palette.Gold.WithAlpha(0.06f), TextAlignmentOptions.Center);
            Place(two.rectTransform, new Vector2(215f, 55f), new Vector2(240f, 260f));
            two.text = "II";

            TMP_Text three = NewText("WatermarkIII", planRoot, 160f, Palette.Gold.WithAlpha(0.055f), TextAlignmentOptions.Center);
            Place(three.rectTransform, new Vector2(430f, 20f), new Vector2(320f, 320f));
            three.text = "III";
        }

        void BuildActFrame(Vector2 center, Vector2 size)
        {
            Frame(planRoot, center, size, Palette.Gold.WithAlpha(0.22f), 2f);
            CornerDiamonds(planRoot, center, new Vector2(size.x * 0.5f, size.y * 0.5f), 10f,
                Palette.Gold.WithAlpha(0.45f));
        }

        void BuildActHeader(int actIndex, Vector2 position, float width, float fontSize, float letterSpacing)
        {
            if (actLabels == null)
            {
                actLabels = new TMP_Text[ActKeys.Length];
            }

            Image plate = NewImage("ActPlate" + actIndex, planRoot, Palette.Ink.WithAlpha(0.98f));
            Place(plate.rectTransform, position, new Vector2(width, 24f));
            Frame(planRoot, position, new Vector2(width, 24f), Palette.Gold.WithAlpha(0.5f), 1f);

            TMP_Text label = NewText("ActLabel" + actIndex, planRoot, fontSize, Palette.Gold,
                TextAlignmentOptions.Center);
            Place(label.rectTransform, position, new Vector2(width - 14f, 22f));
            label.characterSpacing = letterSpacing;
            label.text = L.T(ActKeys[actIndex]);
            actLabels[actIndex] = label;

            Diamond(planRoot, position + new Vector2(-width * 0.5f, 0f), 8f, Palette.Gold);
            Diamond(planRoot, position + new Vector2(width * 0.5f, 0f), 8f, Palette.Gold);
        }

        void BuildLinks()
        {
            linkBases = new Image[links.Length];
            linkCores = new Image[links.Length];
            linkBeads = new Image[links.Length];

            for (int i = 0; i < links.Length; i++)
            {
                Vector2 from = rooms[links[i].A].Pos + new Vector2(0f, MarkerOffsetY);
                Vector2 to = rooms[links[i].B].Pos + new Vector2(0f, MarkerOffsetY);

                linkBases[i] = Line(planRoot, from, to, 7f, Palette.Ink.WithAlpha(0.9f));
                linkCores[i] = Line(planRoot, from, to, 2.5f, Palette.Bone.WithAlpha(0.1f));

                Image bead = Diamond(planRoot, (from + to) * 0.5f, 8f, Palette.Bone.WithAlpha(0.1f));
                linkBeads[i] = bead;
            }
        }

        void BuildNodes()
        {
            nodeViews = new NodeView[rooms.Length];
            for (int i = 0; i < rooms.Length; i++)
            {
                nodeViews[i] = BuildNode(rooms[i], i);
            }
        }

        NodeView BuildNode(Room room, int index)
        {
            var view = new NodeView();
            view.Room = room;
            view.Index = index;

            view.Root = NewRect("Room_" + room.Id, planRoot);
            Place(view.Root, room.Pos, new Vector2(210f, 150f));

            // Мягкое свечение и пульс-кольцо текущей комнаты.
            view.Glow = NewImage("Glow", view.Root, Palette.Amber.WithAlpha(0f), Art.Glow);
            Place(view.Glow.rectTransform, new Vector2(0f, MarkerOffsetY), new Vector2(150f, 150f));

            view.Ring = NewImage("Pulse", view.Root, Palette.Amber.WithAlpha(0f), RingSprite);
            Place(view.Ring.rectTransform, new Vector2(0f, MarkerOffsetY), new Vector2(110f, 110f));

            // Ромб-комната: рамка + заливка + точка-искра.
            view.Marker = NewRect("Marker", view.Root);
            Place(view.Marker, new Vector2(0f, MarkerOffsetY), new Vector2(120f, 120f));

            view.Frame = Diamond(view.Marker, Vector2.zero, 78f, Palette.Gold);
            view.Core = Diamond(view.Marker, Vector2.zero, 62f, Palette.Deep);
            view.Dot = Diamond(view.Marker, Vector2.zero, 12f, Palette.Porcelain);

            // Печать босса (восковая) — появляется, когда босс повержен.
            view.SealOuter = NewImage("SealRing", view.Marker, Palette.Gold, DiscSprite);
            Place(view.SealOuter.rectTransform, new Vector2(42f, 40f), new Vector2(32f, 32f));
            view.SealWax = NewImage("SealWax", view.Marker, Palette.Wine, DiscSprite);
            Place(view.SealWax.rectTransform, new Vector2(42f, 40f), new Vector2(25f, 25f));
            view.SealCrossA = NewImage("SealCrossA", view.Marker, Palette.Porcelain);
            Place(view.SealCrossA.rectTransform, new Vector2(42f, 40f), new Vector2(15f, 2.5f));
            view.SealCrossB = NewImage("SealCrossB", view.Marker, Palette.Porcelain);
            Place(view.SealCrossB.rectTransform, new Vector2(42f, 40f), new Vector2(2.5f, 15f));

            // Метка найденного секрета.
            view.SecretOuter = Diamond(view.Marker, new Vector2(-42f, -14f), 17f, Palette.Gold);
            view.SecretInner = Diamond(view.Marker, new Vector2(-42f, -14f), 8f, Palette.Ink);

            // Рамки выбора (8 уголков) — видны только у выбранной комнаты.
            view.Brackets = new Image[8];
            const float half = 52f;
            view.Brackets[0] = SmallBar(view.Root, new Vector2(-half + 9f, half), new Vector2(18f, 2.5f));
            view.Brackets[1] = SmallBar(view.Root, new Vector2(-half, half - 9f), new Vector2(2.5f, 18f));
            view.Brackets[2] = SmallBar(view.Root, new Vector2(half - 9f, half), new Vector2(18f, 2.5f));
            view.Brackets[3] = SmallBar(view.Root, new Vector2(half, half - 9f), new Vector2(2.5f, 18f));
            view.Brackets[4] = SmallBar(view.Root, new Vector2(-half + 9f, -half), new Vector2(18f, 2.5f));
            view.Brackets[5] = SmallBar(view.Root, new Vector2(-half, -half + 9f), new Vector2(2.5f, 18f));
            view.Brackets[6] = SmallBar(view.Root, new Vector2(half - 9f, -half), new Vector2(18f, 2.5f));
            view.Brackets[7] = SmallBar(view.Root, new Vector2(half, -half + 9f), new Vector2(2.5f, 18f));

            view.Label = NewText("Name", view.Root, 19f, Palette.Bone, TextAlignmentOptions.Center);
            Place(view.Label.rectTransform, new Vector2(0f, -32f), new Vector2(200f, 44f));
            view.Label.enableAutoSizing = true;
            view.Label.fontSizeMin = 12f;
            view.Label.fontSizeMax = 19f;
            view.Label.text = L.T(room.NameKey);

            view.Sub = NewText("Status", view.Root, 12.5f, Palette.Gold, TextAlignmentOptions.Center);
            Place(view.Sub.rectTransform, new Vector2(0f, -60f), new Vector2(200f, 16f));
            view.Sub.characterSpacing = 1.5f;

            return view;
        }

        Image SmallBar(Transform parent, Vector2 position, Vector2 size)
        {
            Image image = NewImage("Bracket", parent, Palette.Candle);
            RectTransform rt = image.rectTransform;
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = position + new Vector2(0f, MarkerOffsetY);
            rt.sizeDelta = size;
            image.gameObject.SetActive(false);
            return image;
        }

        // ------------------------------------------------------------------ Построение: панель комнаты

        void BuildInfoPanel()
        {
            infoRoot = NewRect("Info", contentRoot);
            Place(infoRoot, new Vector2(InfoCenterX, 0f), new Vector2(InfoWidth, InfoHeight));

            Image shadow = NewImage("Shadow", infoRoot, Palette.Ink.WithAlpha(0.55f));
            Place(shadow.rectTransform, new Vector2(7f, -7f), new Vector2(InfoWidth, InfoHeight));

            Image border = NewImage("Border", infoRoot, Palette.Gold.WithAlpha(0.34f));
            Stretch(border.rectTransform);

            Image plate = NewImage("Plate", infoRoot, Palette.Ink.WithAlpha(0.97f));
            Place(plate.rectTransform, Vector2.zero, new Vector2(InfoWidth - 6f, InfoHeight - 6f));

            Frame(infoRoot, Vector2.zero, new Vector2(InfoWidth - 22f, InfoHeight - 22f),
                Palette.Gold.WithAlpha(0.16f), 2f);
            CornerDiamonds(infoRoot, Vector2.zero, new Vector2(InfoWidth * 0.5f - 16f, InfoHeight * 0.5f - 16f),
                11f, Palette.Gold.WithAlpha(0.75f));
            Diamond(infoRoot, new Vector2(0f, InfoHeight * 0.5f - 2f), 16f, Palette.Gold);
            Diamond(infoRoot, new Vector2(0f, -InfoHeight * 0.5f + 2f), 12f, Palette.Gold.WithAlpha(0.6f));

            infoAct = NewText("Act", infoRoot, 13f, Palette.Gold, TextAlignmentOptions.Center);
            Place(infoAct.rectTransform, new Vector2(0f, 362f), new Vector2(540f, 18f));
            infoAct.characterSpacing = 4f;

            infoName = NewText("Name", infoRoot, 34f, Palette.Porcelain, TextAlignmentOptions.Center);
            Place(infoName.rectTransform, new Vector2(0f, 318f), new Vector2(540f, 54f));
            infoName.enableAutoSizing = true;
            infoName.fontSizeMin = 20f;
            infoName.fontSizeMax = 34f;

            infoStatus = NewText("Status", infoRoot, 15f, Palette.Bone, TextAlignmentOptions.Center);
            Place(infoStatus.rectTransform, new Vector2(0f, 278f), new Vector2(540f, 20f));
            infoStatus.characterSpacing = 2f;

            Divider(infoRoot, 256f);
            infoCaptionDesc = Caption("CaptionDesc", 236f, "map.info.description");
            infoDesc = NewText("Desc", infoRoot, 17f, Palette.Bone, TextAlignmentOptions.TopLeft);
            Place(infoDesc.rectTransform, new Vector2(0f, 160f), new Vector2(540f, 112f));

            Divider(infoRoot, 92f);
            infoCaptionNext = Caption("CaptionNext", 72f, "map.info.next");
            infoNext = NewText("Next", infoRoot, 17f, Palette.Candle, TextAlignmentOptions.TopLeft);
            Place(infoNext.rectTransform, new Vector2(0f, 22f), new Vector2(540f, 88f));

            Divider(infoRoot, -24f);
            infoRows = NewText("Rows", infoRoot, 14.5f, Palette.Bone, TextAlignmentOptions.TopLeft);
            Place(infoRows.rectTransform, new Vector2(0f, -78f), new Vector2(540f, 100f));

            infoCaptionMore = Caption("CaptionMore", -146f, "map.info.details");
            infoMore = NewText("More", infoRoot, 15f, Palette.Candle, TextAlignmentOptions.TopLeft);
            Place(infoMore.rectTransform, new Vector2(0f, -222f), new Vector2(540f, 140f));

            infoHint = NewText("Hint", infoRoot, 13f, Palette.Gold.WithAlpha(0.8f),
                TextAlignmentOptions.Center);
            Place(infoHint.rectTransform, new Vector2(0f, -356f), new Vector2(540f, 34f));
        }

        TMP_Text Caption(string name, float y, string key)
        {
            TMP_Text text = NewText(name, infoRoot, 13f, Palette.Gold, TextAlignmentOptions.Left);
            Place(text.rectTransform, new Vector2(0f, y), new Vector2(540f, 18f));
            text.characterSpacing = 3f;
            text.text = L.T(key);
            return text;
        }

        void Divider(Transform parent, float y)
        {
            Line(parent, new Vector2(-250f, y), new Vector2(250f, y), 1.5f, Palette.Gold.WithAlpha(0.28f));
            Diamond(parent, new Vector2(0f, y), 7f, Palette.Gold.WithAlpha(0.65f));
        }

        // ------------------------------------------------------------------ Построение: легенда/статистика/подсказка

        void BuildLegend()
        {
            RectTransform panel = BuildBottomPlate("Legend", new Vector2(PlanCenterX, BottomPanelsY), PlanWidth);

            legendTitle = NewText("LegendTitle", panel, 13f, Palette.Gold, TextAlignmentOptions.Left);
            Place(legendTitle.rectTransform, new Vector2(-370f, 24f), new Vector2(300f, 20f));
            legendTitle.characterSpacing = 3f;

            string[] keys = { "map.legend.current", "map.legend.boss", "map.legend.secret", "map.legend.unknown", "map.legend.path" };
            float[] centers = { -420f, -210f, 0f, 210f, 420f };
            for (int i = 0; i < keys.Length; i++)
            {
                BuildLegendItem(panel, centers[i], i);
                legendLabels[i] = NewText("LegendLabel" + i, panel, 13f, Palette.Bone, TextAlignmentOptions.Left);
                Place(legendLabels[i].rectTransform, new Vector2(centers[i] + 18f, -10f), new Vector2(150f, 20f));
                legendLabels[i].text = L.T(keys[i]);
            }
        }

        void BuildLegendItem(RectTransform panel, float centerX, int kind)
        {
            switch (kind)
            {
                case 0:
                    // текущая комната: ромб с пульсом
                    Diamond(panel, new Vector2(centerX - 78f, -10f), 18f, Palette.Amber);
                    Diamond(panel, new Vector2(centerX - 78f, -10f), 8f, Palette.Ink);
                    break;
                case 1:
                    // босс: восковая печать
                    Image ring = NewImage("LegendSealRing", panel, Palette.Gold, DiscSprite);
                    Place(ring.rectTransform, new Vector2(centerX - 78f, -10f), new Vector2(21f, 21f));
                    Image wax = NewImage("LegendSealWax", panel, Palette.Wine, DiscSprite);
                    Place(wax.rectTransform, new Vector2(centerX - 78f, -10f), new Vector2(16f, 16f));
                    Image crossA = NewImage("LegendSealCrossA", panel, Palette.Porcelain);
                    Place(crossA.rectTransform, new Vector2(centerX - 78f, -10f), new Vector2(10f, 1.6f));
                    Image crossB = NewImage("LegendSealCrossB", panel, Palette.Porcelain);
                    Place(crossB.rectTransform, new Vector2(centerX - 78f, -10f), new Vector2(1.6f, 10f));
                    break;
                case 2:
                    // секрет: золотой ромб
                    Diamond(panel, new Vector2(centerX - 78f, -10f), 15f, Palette.Gold);
                    Diamond(panel, new Vector2(centerX - 78f, -10f), 6f, Palette.Ink);
                    break;
                case 3:
                    // не открыто: тусклый ромб
                    Diamond(panel, new Vector2(centerX - 78f, -10f), 15f, Palette.Slate);
                    break;
                default:
                    // проход: короткая линия
                    Line(panel, new Vector2(centerX - 90f, -10f), new Vector2(centerX - 64f, -10f), 3f,
                        Palette.Gold.WithAlpha(0.5f));
                    Diamond(panel, new Vector2(centerX - 78f, -10f), 6f, Palette.Gold.WithAlpha(0.8f));
                    break;
            }
        }

        void BuildStats()
        {
            RectTransform panel = BuildBottomPlate("Stats", new Vector2(InfoCenterX, BottomPanelsY), InfoWidth);

            statsTitle = NewText("StatsTitle", panel, 13f, Palette.Gold, TextAlignmentOptions.Left);
            Place(statsTitle.rectTransform, new Vector2(-150f, 24f), new Vector2(260f, 20f));
            statsTitle.characterSpacing = 3f;

            statsLineA = NewText("StatsA", panel, 15f, Palette.Bone, TextAlignmentOptions.Center);
            Place(statsLineA.rectTransform, new Vector2(0f, 0f), new Vector2(580f, 20f));

            statsLineB = NewText("StatsB", panel, 15f, Palette.Bone, TextAlignmentOptions.Center);
            Place(statsLineB.rectTransform, new Vector2(0f, -24f), new Vector2(580f, 20f));
        }

        RectTransform BuildBottomPlate(string name, Vector2 position, float width)
        {
            RectTransform root = NewRect(name, contentRoot);
            Place(root, position, new Vector2(width, PanelHeight));

            Image shadow = NewImage("Shadow", root, Palette.Ink.WithAlpha(0.5f));
            Place(shadow.rectTransform, new Vector2(5f, -5f), new Vector2(width, PanelHeight));

            Image border = NewImage("Border", root, Palette.Gold.WithAlpha(0.28f));
            Stretch(border.rectTransform);

            Image plate = NewImage("Plate", root, Palette.Ink.WithAlpha(0.94f));
            Place(plate.rectTransform, Vector2.zero, new Vector2(width - 5f, PanelHeight - 5f));

            Frame(root, Vector2.zero, new Vector2(width - 16f, PanelHeight - 16f), Palette.Gold.WithAlpha(0.12f), 1f);
            CornerDiamonds(root, Vector2.zero, new Vector2(width * 0.5f - 12f, PanelHeight * 0.5f - 12f), 8f,
                Palette.Gold.WithAlpha(0.5f));
            return root;
        }

        void BuildControls()
        {
            controlsHint = NewText("Controls", contentRoot, 14f, Palette.Bone.WithAlpha(0.62f),
                TextAlignmentOptions.Center);
            Place(controlsHint.rectTransform, new Vector2(0f, -524f), new Vector2(1600f, 24f));
            controlsHint.text = L.T("map.hint.controls");
        }

        // ------------------------------------------------------------------ Утилиты uGUI

        static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rt = go.GetComponent<RectTransform>();
            rt.SetParent(parent, false);
            return rt;
        }

        static Image NewImage(string name, Transform parent, Color color, Sprite sprite = null)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.color = color;
            image.sprite = sprite != null ? sprite : Art.Solid;
            image.raycastTarget = false;
            Stretch(image.rectTransform);
            return image;
        }

        TMP_Text NewText(string name, Transform parent, float size, Color color, TextAlignmentOptions align)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var text = go.AddComponent<TextMeshProUGUI>();
            if (font != null)
            {
                text.font = font;
            }

            text.fontSize = size;
            text.color = color;
            text.alignment = align;
            text.raycastTarget = false;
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

        static void Stretch(RectTransform rt)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        /// <summary>Полоса у левого (anchorX=0) или правого (anchorX=1) края экрана.</summary>
        static void AnchoredStrip(RectTransform rt, Vector2 anchorMin, Vector2 anchorMax, float x, float thickness)
        {
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = new Vector2(x, 0f);
            rt.sizeDelta = new Vector2(thickness, 0f);
        }

        static Image Diamond(Transform parent, Vector2 position, float size, Color color)
        {
            Image image = NewImage("Diamond", parent, color);
            Place(image.rectTransform, position, new Vector2(size, size));
            image.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 45f);
            return image;
        }

        static Image Line(Transform parent, Vector2 from, Vector2 to, float thickness, Color color)
        {
            Image image = NewImage("Line", parent, color);
            RectTransform rt = image.rectTransform;
            Vector2 delta = to - from;
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = (from + to) * 0.5f;
            rt.sizeDelta = new Vector2(delta.magnitude, thickness);
            rt.localRotation = Quaternion.Euler(0f, 0f, Mathf.Atan2(delta.y, delta.x) * Mathf.Rad2Deg);
            return image;
        }

        static void Frame(Transform parent, Vector2 center, Vector2 size, Color color, float thickness)
        {
            float halfX = size.x * 0.5f;
            float halfY = size.y * 0.5f;
            Line(parent, center + new Vector2(-halfX, halfY), center + new Vector2(halfX, halfY), thickness, color);
            Line(parent, center + new Vector2(-halfX, -halfY), center + new Vector2(halfX, -halfY), thickness, color);
            Line(parent, center + new Vector2(-halfX, -halfY), center + new Vector2(-halfX, halfY), thickness, color);
            Line(parent, center + new Vector2(halfX, -halfY), center + new Vector2(halfX, halfY), thickness, color);
        }

        static void CornerDiamonds(Transform parent, Vector2 center, Vector2 half, float size, Color color)
        {
            Diamond(parent, center + new Vector2(-half.x, half.y), size, color);
            Diamond(parent, center + new Vector2(half.x, half.y), size, color);
            Diamond(parent, center + new Vector2(-half.x, -half.y), size, color);
            Diamond(parent, center + new Vector2(half.x, -half.y), size, color);
        }
    }
}
