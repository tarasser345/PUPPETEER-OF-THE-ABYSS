using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Меню Кристиана: контекстные темы разговора (открываются по прогрессу) и магазин.
    /// uGUI + TMP, управление клавиатурой (W/S/стрелки, E/Enter, Esc, цифры 1–9).
    /// </summary>
    public class KrisMenu : MonoBehaviour
    {
        public static KrisMenu Instance { get; private set; }

        public static bool IsOpen
        {
            get { return Instance != null && Instance.open; }
        }

        public bool InDialogue { get; private set; }

        public bool InTopicMenu
        {
            get { return inTalkMenu; }
        }

        public string GreetingKeyForTest
        {
            get { return activeGreeting; }
        }

        enum OptionAction
        {
            Talk,
            TalkMenu,
            Book,
            Archive,
            Back,
            Shop,
            Relics,
            Leave
        }

        sealed class Option
        {
            public string LabelKey;
            public string TalkKey;
            public OptionAction Action;
        }

        static readonly Key[] DigitKeys =
        {
            Key.Digit1, Key.Digit2, Key.Digit3, Key.Digit4, Key.Digit5,
            Key.Digit6, Key.Digit7, Key.Digit8, Key.Digit9
        };

        readonly List<Option> options = new List<Option>();
        readonly TMP_Text[] optionTexts = new TMP_Text[12];

        bool open;
        float openedAt;
        Canvas canvas;
        TMP_Text titleText;
        TMP_Text bodyText;
        TMP_Text hintText;
        int index;
        string currentTalk;
        bool inTalkMenu;
        string activeGreeting = "kris.menu.greeting";

        public static KrisMenu Create()
        {
            var go = new GameObject("~KrisMenu");
            var menu = go.AddComponent<KrisMenu>();
            menu.Init();
            Instance = menu;
            menu.canvas.gameObject.SetActive(false);
            return menu;
        }

        void Init()
        {
            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 125;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            Image back = NewImage("Backdrop", canvasGo.transform);
            Stretch(back.rectTransform);
            back.color = new Color(0.02f, 0.025f, 0.035f, 0.78f);

            Image panel = NewImage("Panel", canvasGo.transform);
            RectTransform panelRt = panel.rectTransform;
            panelRt.anchorMin = new Vector2(0.5f, 0.5f);
            panelRt.anchorMax = new Vector2(0.5f, 0.5f);
            panelRt.pivot = new Vector2(0.5f, 0.5f);
            panelRt.sizeDelta = new Vector2(1020f, 700f);
            panel.color = new Color(0.055f, 0.06f, 0.075f, 0.96f);

            titleText = NewText("Title", panelRt, 40f, new Color(0.93f, 0.88f, 0.78f), TextAlignmentOptions.Center);
            Place(titleText.rectTransform, new Vector2(0f, 305f), new Vector2(940f, 56f));

            bodyText = NewText("Body", panelRt, 23f, new Color(0.85f, 0.8f, 0.73f), TextAlignmentOptions.Top);
            Place(bodyText.rectTransform, new Vector2(0f, 230f), new Vector2(920f, 110f));

            for (int i = 0; i < optionTexts.Length; i++)
            {
                optionTexts[i] = NewText("Option" + i, panelRt, 24f, new Color(1f, 0.89f, 0.69f),
                    TextAlignmentOptions.Left);
                Place(optionTexts[i].rectTransform, new Vector2(0f, 120f - i * 36f), new Vector2(900f, 32f));
                optionTexts[i].gameObject.SetActive(false);
            }

            hintText = NewText("Hint", panelRt, 21f, new Color(0.82f, 0.8f, 0.74f), TextAlignmentOptions.Center);
            Place(hintText.rectTransform, new Vector2(0f, -315f), new Vector2(940f, 40f));

            titleText.text = L.T("kris.menu.title");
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
            catch (System.Exception)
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

        void BuildOptions()
        {
            options.Clear();
            if (inTalkMenu)
            {
                BuildTalkTopics();
                options.Add(new Option
                {
                    LabelKey = "kris.opt.back",
                    Action = OptionAction.Back
                });
                return;
            }

            options.Add(new Option
            {
                LabelKey = "kris.opt.talk",
                Action = OptionAction.TalkMenu
            });

            if (GameSession.RelicMonocle || GameSession.RelicTicket || GameSession.Box13Found
                || GameSession.OperaSecretFound || GameSession.CircusSecretFound || GameSession.ShadowDefeated)
            {
                options.Add(new Option
                {
                    LabelKey = "kris.opt.relics",
                    Action = OptionAction.Relics
                });
            }

            options.Add(new Option
            {
                LabelKey = "kris.opt.book",
                Action = OptionAction.Book
            });
            options.Add(new Option
            {
                LabelKey = "kris.opt.archive",
                Action = OptionAction.Archive
            });
            options.Add(new Option
            {
                LabelKey = "kris.opt.shop",
                Action = OptionAction.Shop
            });
            options.Add(new Option
            {
                LabelKey = "kris.opt.leave",
                Action = OptionAction.Leave
            });
        }

        void BuildTalkTopics()
        {
            AddTalk("kris.opt.theatre", "kris.talk.theatre");
            AddTalk("kris.opt.souls", "kris.talk.souls");
            AddTalk("kris.opt.soulless", "kris.talk.soulless");

            if (GameSession.Deaths >= 3)
            {
                AddTalk("kris.opt.deaths", "kris.talk.deaths");
            }

            if (GameSession.RichterDefeated)
            {
                AddTalk("kris.opt.stability", "kris.talk.stability");
            }

            if (GameSession.BonnieDefeated)
            {
                AddTalk("kris.opt.after_circus", "kris.talk.after_circus");
            }

            if (GameSession.TrialCleared)
            {
                AddTalk("kris.opt.trial", "kris.talk.trial");
            }

            if (GameSession.OperaSecretFound)
            {
                AddTalk("kris.opt.deafbox", "kris.talk.deafbox");
            }

            if (GameSession.CircusSecretFound)
            {
                AddTalk("kris.opt.cage0", "kris.talk.cage0");
            }

            if (GameSession.BossDefeated && GameSession.RichterDefeated && GameSession.BonnieDefeated)
            {
                AddTalk(GameSession.PuppeteerRevealed ? "kris.opt.puppeteer" : "kris.opt.puppeteer",
                    GameSession.PuppeteerRevealed ? "kris.talk.puppeteer_after" : "kris.talk.puppeteer");
            }
        }

        void AddTalk(string labelKey, string talkKey)
        {
            options.Add(new Option
            {
                LabelKey = labelKey,
                TalkKey = talkKey,
                Action = OptionAction.Talk
            });
        }

        public void Open()
        {
            if (open)
            {
                return;
            }

            open = true;
            InDialogue = false;
            inTalkMenu = false;
            index = 0;
            currentTalk = null;
            activeGreeting = PickGreetingKey();
            openedAt = Time.unscaledTime;
            BuildOptions();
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
            InDialogue = false;
            TimeFx.Suspended = false;
            canvas.gameObject.SetActive(false);
        }

        void OpenShop()
        {
            Close();
            ShopUI shop = ShopUI.Instance != null ? ShopUI.Instance : ShopUI.Create();
            shop.Open();
        }

        /// <summary>Выбор пункта (общий API и для автотеста).</summary>
        public void Choose(int i)
        {
            if (i < 0 || i >= options.Count)
            {
                return;
            }

            Option option = options[i];
            if (option.Action == OptionAction.Talk)
            {
                InDialogue = true;
                currentTalk = option.TalkKey;
                if (GameSession.SeenTalks.Add(option.TalkKey))
                {
                    SaveManager.Save();
                }

                if (option.TalkKey.StartsWith("kris.talk.puppeteer") && !GameSession.PuppeteerRevealed)
                {
                    // Твист — мини-сцена в хабе (нить, свет, голос), а не просто абзац.
                    InDialogue = false;
                    currentTalk = null;
                    Close();
                    if (CutsceneDirector.Instance != null)
                    {
                        CutsceneDirector.Instance.PlayReveal(null);
                    }

                    return;
                }

                Refresh();
                return;
            }

            if (option.Action == OptionAction.TalkMenu)
            {
                inTalkMenu = true;
                index = 0;
                BuildOptions();
                Refresh();
                return;
            }

            if (option.Action == OptionAction.Book)
            {
                OpenBook();
                return;
            }

            if (option.Action == OptionAction.Archive)
            {
                OpenArchive();
                return;
            }

            if (option.Action == OptionAction.Back)
            {
                inTalkMenu = false;
                index = 0;
                BuildOptions();
                Refresh();
                return;
            }

            if (option.Action == OptionAction.Shop)
            {
                OpenShop();
                return;
            }

            if (option.Action == OptionAction.Relics)
            {
                OpenRelics();
                return;
            }

            Close();
        }

        void OpenRelics()
        {
            var body = new System.Text.StringBuilder();
            if (GameSession.RelicMonocle)
            {
                body.Append(L.T("relics.monocle")).Append("\n\n");
            }

            if (GameSession.RelicTicket)
            {
                body.Append(L.T(GameSession.TicketUsed ? "relics.ticket_used" : "relics.ticket")).Append("\n\n");
            }

            if (GameSession.ShadowDefeated)
            {
                body.Append(L.T("relics.shadow")).Append("\n\n");
            }

            if (GameSession.Box13Found)
            {
                body.Append(L.T("relics.box13")).Append("\n\n");
            }

            if (GameSession.OperaSecretFound)
            {
                body.Append(L.T("relics.opera_secret")).Append("\n\n");
            }

            if (GameSession.CircusSecretFound)
            {
                body.Append(L.T("relics.circus_secret")).Append("\n\n");
            }

            if (GameSession.Bows > 0)
            {
                body.Append(string.Format(L.T("relics.bows"), GameSession.Bows)).Append('\n');
            }

            if (body.Length == 0)
            {
                body.Append(L.T("relics.empty"));
            }

            Close();
            LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
            panel.Open("relics.title", "relics.title");
            panel.SetBody(body.ToString());
        }

        void OpenBook()
        {
            // Прочтение «Книги зала» — условие истинной концовки (GameSession.BookRead).
            GameSession.BookRead = true;
            SaveManager.Save();

            var body = new System.Text.StringBuilder();
            AddBookBoss(body, "boss.usher", GameSession.BossDefeated);
            AddBookBoss(body, "boss.richter", GameSession.RichterDefeated);
            AddBookBoss(body, "boss.bonnie", GameSession.BonnieDefeated);
            AddBookBoss(body, "boss.black", GameSession.BlackDefeated);
            AddBookBoss(body, "boss.director", GameSession.DirectorDefeated);
            if (GameSession.Box13Found)
            {
                body.Append(string.Format(L.T("book.line.secret"), L.T("playbill.box13.title"))).Append('\n');
            }

            if (GameSession.OperaSecretFound)
            {
                body.Append(string.Format(L.T("book.line.secret"), L.T("secret.opera.title"))).Append('\n');
            }

            if (GameSession.CircusSecretFound)
            {
                body.Append(string.Format(L.T("book.line.secret"), L.T("secret.circus.title"))).Append('\n');
            }

            if (GameSession.ShadowDefeated)
            {
                body.Append(string.Format(L.T("book.line.secret"), L.T("boss.shadow"))).Append('\n');
            }

            body.Append(string.Format(L.T("book.line.bow"), GameSession.Bows)).Append('\n');
            body.Append(string.Format(L.T("book.line.deaths"), GameSession.Deaths)).Append('\n');
            body.Append(L.T("book.line.ticket")).Append('\n');
            if (GameSession.PuppeteerRevealed)
            {
                body.Append(L.T("book.line.reveal")).Append('\n');
            }

            body.Append(string.Format(L.T("book.line.archive"), BestiaryPanel.ArchiveDiscovered,
                BestiaryPanel.ArchiveTotal)).Append('\n');

            // «Книга зала прочитана» — условие истинной концовки Акта III (флаг добавляет act3-agent;
            // рефлексия сохраняет компиляцию до слияния и после него).
            if (!RunStats.Flag("BookRead") && RunStats.TrySetFlag("BookRead"))
            {
                SaveManager.Save();
            }

            Close();
            LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
            panel.Open("book.title", "book.title");
            panel.SetBody(body.ToString());
        }

        void OpenArchive()
        {
            Close();
            BestiaryPanel.OpenArchive();
        }

        static void AddBookBoss(System.Text.StringBuilder body, string bossKey, bool defeated)
        {
            if (defeated)
            {
                body.Append(string.Format(L.T("book.line.boss"), L.T(bossKey))).Append('\n');
            }
        }

        public void Back()
        {
            if (InDialogue)
            {
                InDialogue = false;
                currentTalk = null;
                Refresh();
                return;
            }

            if (inTalkMenu)
            {
                inTalkMenu = false;
                index = 0;
                BuildOptions();
                Refresh();
                return;
            }

            Close();
        }

        public void OpenShopForTest()
        {
            OpenShop();
        }

        public void OpenBookForTest()
        {
            Open();
            OpenBook();
        }

        public void OpenArchiveForTest()
        {
            Open();
            OpenArchive();
        }

        void Refresh()
        {
            if (!open)
            {
                return;
            }

            bool dialogue = InDialogue;
            for (int i = 0; i < optionTexts.Length; i++)
            {
                bool visible = !dialogue && i < options.Count;
                optionTexts[i].gameObject.SetActive(visible);
                if (visible)
                {
                    string label = L.T(options[i].LabelKey);
                    if (options[i].Action == OptionAction.Talk
                        && !string.IsNullOrEmpty(options[i].TalkKey)
                        && !GameSession.SeenTalks.Contains(options[i].TalkKey))
                    {
                        label += L.T("kris.menu.new");
                    }

                    optionTexts[i].text = (index == i ? "> " : "  ") + (i + 1) + ". " + label;
                }
            }

            if (dialogue)
            {
                bodyText.text = L.T(currentTalk);
                hintText.text = L.T("kris.menu.back");
            }
            else
            {
                bodyText.text = L.T(activeGreeting);
                hintText.text = L.T("kris.menu.hint");
            }
        }

        /// <summary>
        /// Приветствие по прогрессу: контекстные реплики показываются один раз,
        /// затем Кристиан переходит к базовому/финальному приветствию.
        /// </summary>
        static string PickGreetingKey()
        {
            string key = ContextGreetingKey();
            if (key != "kris.menu.greeting" && key != "kris.menu.greeting_final"
                && GameSession.LastGreeting == key)
            {
                key = GameSession.BossDefeated && GameSession.RichterDefeated && GameSession.BonnieDefeated
                    ? "kris.menu.greeting_final"
                    : "kris.menu.greeting";
            }

            if (GameSession.LastGreeting != key)
            {
                GameSession.LastGreeting = key;
                SaveManager.Save();
            }

            return key;
        }

        static string ContextGreetingKey()
        {
            bool finale = GameSession.BossDefeated && GameSession.RichterDefeated && GameSession.BonnieDefeated;
            if (finale)
            {
                return "kris.menu.greeting_final";
            }

            if (GameSession.PuppeteerRevealed)
            {
                return "kris.greet.after_reveal";
            }

            if (GameSession.OperaSecretFound && GameSession.CircusSecretFound)
            {
                return "kris.greet.after_secrets";
            }

            if (GameSession.RichterDefeated)
            {
                return "kris.greet.after_richter";
            }

            if (GameSession.BossDefeated)
            {
                return "kris.greet.after_usher";
            }

            if (GameSession.TrialCleared)
            {
                return "kris.greet.after_trial";
            }

            if (GameSession.Box13Found || GameSession.OperaSecretFound || GameSession.CircusSecretFound
                || GameSession.ShadowDefeated)
            {
                return "kris.greet.relic";
            }

            if (GameSession.Pips <= 4)
            {
                return "kris.greet.hurt";
            }

            if (GameSession.Souls < 30)
            {
                return "kris.greet.broke";
            }

            return "kris.menu.greeting";
        }

        void Update()
        {
            if (!open)
            {
                return;
            }

            if (Time.unscaledTime - openedAt < 0.2f)
            {
                return;
            }

            Keyboard keyboard = Keyboard.current;
            if (keyboard == null)
            {
                return;
            }

            if (keyboard[Key.Escape].wasPressedThisFrame)
            {
                Back();
                return;
            }

            if (InDialogue)
            {
                if (keyboard[Key.E].wasPressedThisFrame || keyboard[Key.Enter].wasPressedThisFrame
                    || keyboard[Key.Space].wasPressedThisFrame)
                {
                    Back();
                }

                return;
            }

            if (keyboard[Key.W].wasPressedThisFrame || keyboard[Key.UpArrow].wasPressedThisFrame)
            {
                index = (index + options.Count - 1) % options.Count;
                Refresh();
            }
            else if (keyboard[Key.S].wasPressedThisFrame || keyboard[Key.DownArrow].wasPressedThisFrame)
            {
                index = (index + 1) % options.Count;
                Refresh();
            }
            else if (keyboard[Key.E].wasPressedThisFrame || keyboard[Key.Enter].wasPressedThisFrame)
            {
                Choose(index);
            }
            else
            {
                int count = Mathf.Min(DigitKeys.Length, options.Count);
                for (int i = 0; i < count; i++)
                {
                    if (keyboard[DigitKeys[i]].wasPressedThisFrame)
                    {
                        index = i;
                        Choose(i);
                        return;
                    }
                }
            }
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
