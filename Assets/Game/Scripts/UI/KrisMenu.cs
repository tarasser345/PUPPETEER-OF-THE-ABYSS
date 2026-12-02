using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Меню Кристиана: выбор между темами разговора и магазином.
    /// uGUI + TMP, управление клавиатурой (W/S/стрелки, E/Enter, Esc, цифры 1–5).
    /// </summary>
    public class KrisMenu : MonoBehaviour
    {
        public static KrisMenu Instance { get; private set; }

        public static bool IsOpen
        {
            get { return Instance != null && Instance.open; }
        }

        public bool InDialogue { get; private set; }

        static readonly string[] OptionKeys =
        {
            "kris.opt.theatre", "kris.opt.souls", "kris.opt.soulless", "kris.opt.shop", "kris.opt.leave"
        };

        static readonly string[] TalkKeys =
        {
            "kris.talk.theatre", "kris.talk.souls", "kris.talk.soulless"
        };

        static readonly Key[] DigitKeys =
        {
            Key.Digit1, Key.Digit2, Key.Digit3, Key.Digit4, Key.Digit5
        };

        bool open;
        float openedAt;
        Canvas canvas;
        TMP_Text titleText;
        TMP_Text bodyText;
        TMP_Text hintText;
        readonly TMP_Text[] options = new TMP_Text[5];
        int index;
        string currentTalk;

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
            panelRt.sizeDelta = new Vector2(980f, 640f);
            panel.color = new Color(0.055f, 0.06f, 0.075f, 0.96f);

            titleText = NewText("Title", panelRt, 42f, new Color(0.93f, 0.88f, 0.78f), TextAlignmentOptions.Center);
            Place(titleText.rectTransform, new Vector2(0f, 275f), new Vector2(900f, 60f));

            bodyText = NewText("Body", panelRt, 25f, new Color(0.85f, 0.8f, 0.73f), TextAlignmentOptions.Top);
            Place(bodyText.rectTransform, new Vector2(0f, 175f), new Vector2(880f, 150f));

            for (int i = 0; i < options.Length; i++)
            {
                options[i] = NewText("Option" + i, panelRt, 28f, new Color(1f, 0.89f, 0.69f),
                    TextAlignmentOptions.Left);
                Place(options[i].rectTransform, new Vector2(0f, 70f - i * 52f), new Vector2(860f, 46f));
            }

            hintText = NewText("Hint", panelRt, 21f, new Color(0.82f, 0.8f, 0.74f), TextAlignmentOptions.Center);
            Place(hintText.rectTransform, new Vector2(0f, -275f), new Vector2(900f, 40f));

            titleText.text = L.T("kris.menu.title");
            hintText.text = L.T("kris.menu.hint");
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

        public void Open()
        {
            if (open)
            {
                return;
            }

            open = true;
            InDialogue = false;
            index = 0;
            currentTalk = null;
            openedAt = Time.unscaledTime;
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

        /// <summary>Выбор пункта (общий и для автотеста).</summary>
        public void Choose(int i)
        {
            if (i < 0 || i >= OptionKeys.Length)
            {
                return;
            }

            if (i < TalkKeys.Length)
            {
                InDialogue = true;
                currentTalk = TalkKeys[i];
                Refresh();
                return;
            }

            if (i == 3)
            {
                OpenShop();
            }
            else
            {
                Close();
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

            Close();
        }

        public void OpenShopForTest()
        {
            OpenShop();
        }

        void Refresh()
        {
            if (!open)
            {
                return;
            }

            bool dialogue = InDialogue;
            for (int i = 0; i < options.Length; i++)
            {
                options[i].gameObject.SetActive(!dialogue && i < OptionKeys.Length);
                if (!dialogue)
                {
                    options[i].text = (index == i ? "> " : "  ") + (i + 1) + ". " + L.T(OptionKeys[i]);
                }
            }

            if (dialogue)
            {
                bodyText.text = L.T(currentTalk);
                hintText.text = L.T("kris.menu.back");
            }
            else
            {
                bodyText.text = L.T("kris.menu.greeting");
                hintText.text = L.T("kris.menu.hint");
            }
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
                index = (index + OptionKeys.Length - 1) % OptionKeys.Length;
                Refresh();
            }
            else if (keyboard[Key.S].wasPressedThisFrame || keyboard[Key.DownArrow].wasPressedThisFrame)
            {
                index = (index + 1) % OptionKeys.Length;
                Refresh();
            }
            else if (keyboard[Key.E].wasPressedThisFrame || keyboard[Key.Enter].wasPressedThisFrame)
            {
                Choose(index);
            }
            else
            {
                for (int i = 0; i < OptionKeys.Length; i++)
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
