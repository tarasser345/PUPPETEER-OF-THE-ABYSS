using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Экран чтения программок и записок (идея агента «программки-лор»).
    /// uGUI + TMP, открывается из Playbill; игра ставится на паузу, выход — E/Esc.
    /// </summary>
    public class LorePanel : MonoBehaviour
    {
        public static LorePanel Instance { get; private set; }

        public static bool IsOpen
        {
            get { return Instance != null && Instance.open; }
        }

        bool open;
        float openedAt;
        Canvas canvas;
        TMP_Text titleText;
        TMP_Text bodyText;
        TMP_Text hintText;

        public static LorePanel Create()
        {
            var go = new GameObject("~LorePanel");
            var panel = go.AddComponent<LorePanel>();
            panel.Init();
            panel.canvas.gameObject.SetActive(false);
            Instance = panel;
            return panel;
        }

        void Init()
        {
            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 128;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            Image back = NewImage("Backdrop", canvasGo.transform);
            Stretch(back.rectTransform);
            back.color = new Color(0.02f, 0.02f, 0.03f, 0.82f);

            Image paper = NewImage("Paper", canvasGo.transform);
            RectTransform paperRt = paper.rectTransform;
            paperRt.anchorMin = new Vector2(0.5f, 0.5f);
            paperRt.anchorMax = new Vector2(0.5f, 0.5f);
            paperRt.pivot = new Vector2(0.5f, 0.5f);
            paperRt.sizeDelta = new Vector2(980f, 760f);
            paper.color = new Color(0.72f, 0.65f, 0.5f, 0.96f);

            titleText = NewText("Title", paperRt, 38f, new Color(0.16f, 0.1f, 0.09f), TextAlignmentOptions.Center);
            Place(titleText.rectTransform, new Vector2(0f, 300f), new Vector2(880f, 80f));
            // Phase 6: новые афишные заголовки длиннее прежних — авторазмер не даём вылезти за лист.
            titleText.enableAutoSizing = true;
            titleText.fontSizeMin = 24f;
            titleText.fontSizeMax = 38f;

            bodyText = NewText("Body", paperRt, 25f, new Color(0.2f, 0.13f, 0.12f), TextAlignmentOptions.TopLeft);
            Place(bodyText.rectTransform, new Vector2(0f, 10f), new Vector2(860f, 480f));
            // Переписанные программки стали чуть длиннее: если текст не влезает — мягко уменьшаем кегль.
            bodyText.enableAutoSizing = true;
            bodyText.fontSizeMin = 18f;
            bodyText.fontSizeMax = 25f;

            hintText = NewText("Hint", paperRt, 21f, new Color(0.28f, 0.17f, 0.13f), TextAlignmentOptions.Center);
            Place(hintText.rectTransform, new Vector2(0f, -330f), new Vector2(880f, 40f));
            hintText.text = L.T("lore.hint");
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

        /// <summary>Открыть экран с заголовком и текстом (ключи локализации).</summary>
        public void Open(string titleKey, string bodyKey)
        {
            if (open)
            {
                return;
            }

            open = true;
            openedAt = Time.unscaledTime;
            titleText.text = L.T(titleKey);
            bodyText.text = L.T(bodyKey);
            hintText.text = L.T("lore.hint");
            canvas.gameObject.SetActive(true);
            TimeFx.Suspended = true;
        }

        public void Close()
        {
            if (!open)
            {
                return;
            }

            open = false;
            TimeFx.Suspended = false;
            canvas.gameObject.SetActive(false);
        }

        /// <summary>Динамический текст (например, собранные реликвии).</summary>
        public void SetBody(string text)
        {
            if (bodyText != null)
            {
                bodyText.text = text ?? string.Empty;
            }
        }

        void Update()
        {
            if (!open || Time.unscaledTime - openedAt < 0.2f)
            {
                return;
            }

            Keyboard keyboard = Keyboard.current;
            if (keyboard == null)
            {
                return;
            }

            if (keyboard[Key.E].wasPressedThisFrame || keyboard[Key.Escape].wasPressedThisFrame
                || keyboard[Key.Enter].wasPressedThisFrame)
            {
                Close();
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
