using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// РњР°РіР°Р·РёРЅ РљСЂРёСЃС‚РёР°РЅР° (uGUI + TMP): СЃРїРёСЃРѕРє РїСЂРѕРєР°С‡РµРє Р·Р° РґСѓС€Рё, РїРѕРєСѓРїРєР° РєР»Р°РІРёС€Р°РјРё 1вЂ“6,
    /// РІС‹С…РѕРґ РїРѕ E/Esc. РџРѕРєР° РѕРєРЅРѕ РѕС‚РєСЂС‹С‚Рѕ, РёРіСЂРѕРІРѕРµ РІСЂРµРјСЏ РѕСЃС‚Р°РЅРѕРІР»РµРЅРѕ.
    /// </summary>
    public class ShopUI : MonoBehaviour
    {
        public static ShopUI Instance { get; private set; }

        public static bool IsOpen
        {
            get { return Instance != null && Instance.open; }
        }

        static readonly Key[] BuyKeys =
        {
            Key.Digit1, Key.Digit2, Key.Digit3, Key.Digit4, Key.Digit5, Key.Digit6
        };

        bool open;
        float openedAt;
        TMP_Text titleText;
        TMP_Text greetingText;
        TMP_Text soulsText;
        TMP_Text rowsText;
        TMP_Text hintText;
        readonly StringBuilder builder = new StringBuilder();

        public static ShopUI Create()
        {
            var go = new GameObject("~Shop");
            var shop = go.AddComponent<ShopUI>();
            shop.Init();
            Instance = shop;
            shop.gameObject.SetActive(false);
            return shop;
        }

        void Init()
        {
            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 120;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            Image back = NewImage("Backdrop", canvasGo.transform);
            Stretch(back.rectTransform);
            back.color = new Color(0.02f, 0.025f, 0.035f, 0.82f);

            Image panel = NewImage("Panel", canvasGo.transform);
            RectTransform panelRt = panel.rectTransform;
            panelRt.anchorMin = new Vector2(0.5f, 0.5f);
            panelRt.anchorMax = new Vector2(0.5f, 0.5f);
            panelRt.pivot = new Vector2(0.5f, 0.5f);
            panelRt.sizeDelta = new Vector2(980f, 660f);
            panelRt.anchoredPosition = Vector2.zero;
            panel.color = new Color(0.055f, 0.06f, 0.075f, 0.96f);

            titleText = NewText("Title", panelRt, 44f, new Color(0.93f, 0.88f, 0.78f), TextAlignmentOptions.Center);
            Place(titleText.rectTransform, new Vector2(0f, 295f), new Vector2(900f, 60f));

            greetingText = NewText("Greeting", panelRt, 24f, new Color(0.82f, 0.78f, 0.72f), TextAlignmentOptions.Top);
            Place(greetingText.rectTransform, new Vector2(0f, 200f), new Vector2(880f, 110f));

            soulsText = NewText("Souls", panelRt, 26f, new Color(1f, 0.89f, 0.69f), TextAlignmentOptions.Right);
            Place(soulsText.rectTransform, new Vector2(0f, 125f), new Vector2(880f, 40f));

            rowsText = NewText("Rows", panelRt, 26f, new Color(0.9f, 0.86f, 0.8f), TextAlignmentOptions.TopLeft);
            Place(rowsText.rectTransform, new Vector2(0f, -60f), new Vector2(880f, 300f));

            hintText = NewText("Hint", panelRt, 22f, new Color(1f, 0.89f, 0.69f), TextAlignmentOptions.Center);
            Place(hintText.rectTransform, new Vector2(0f, -290f), new Vector2(900f, 40f));

            titleText.text = L.T("shop.title");
            greetingText.text = L.T("shop.greeting");
            hintText.text = L.T("shop.hint");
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
                // TMP РїРѕРґСЃС‚Р°РІРёС‚ С€СЂРёС„С‚ РїРѕ СѓРјРѕР»С‡Р°РЅРёСЋ.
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
            openedAt = Time.unscaledTime;
            Refresh();
            gameObject.SetActive(true);
            TimeFx.Suspended = true;
            if (Game.Hud != null)
            {
                Game.Hud.SetPrompt(null);
                Game.Hud.SetHint(null);
            }
        }

        public void Close()
        {
            if (!open)
            {
                return;
            }

            open = false;
            TimeFx.Suspended = false;
            gameObject.SetActive(false);
        }

        /// <summary>РџРѕРєСѓРїРєР° РїРѕ РёРЅРґРµРєСЃСѓ (РґР»СЏ UI Рё Р°РІС‚РѕС‚РµСЃС‚Р°).</summary>
        public bool TryBuy(int index)
        {
            bool bought = Progression.TryBuy(index);
            if (!bought)
            {
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("shop.no_souls");
                }
            }
            else if (Game.Hud != null)
            {
                bool everythingMaxed = true;
                for (int i = 0; i < Progression.Upgrades.Length; i++)
                {
                    if (!Progression.IsMaxed(i))
                    {
                        everythingMaxed = false;
                        break;
                    }
                }

                Game.Hud.Popup(everythingMaxed ? "kris.react.buy_maxed" : "kris.react.buy");
            }

            Refresh();
            return bought;
        }

        void Refresh()
        {
            if (soulsText == null)
            {
                return;
            }

            soulsText.text = string.Format(L.T("shop.souls_count"), GameSession.Souls);

            builder.Length = 0;
            for (int i = 0; i < Progression.Count; i++)
            {
                Progression.UpgradeDef def = Progression.Upgrades[i];
                int level = Progression.Level(i);
                builder.Append(i + 1).Append(". ").Append(L.T(def.NameKey));
                builder.Append("   ").Append(L.T("shop.level")).Append(' ').Append(level).Append('/').Append(def.MaxLevel);
                if (level >= def.MaxLevel)
                {
                    builder.Append("   ").Append(L.T("shop.maxed"));
                }
                else
                {
                    builder.Append("   ").Append(Progression.Cost(i)).Append(' ').Append(L.T("shop.souls"));
                }

                builder.Append('\n');
            }

            rowsText.text = builder.ToString();
        }

        void Update()
        {
            if (!open)
            {
                return;
            }

            if (Time.unscaledTime - openedAt < 0.25f)
            {
                return;
            }

            if (GameInput.InteractPressed || GameInput.PausePressed)
            {
                Close();
                return;
            }

            Keyboard keyboard = Keyboard.current;
            if (keyboard == null)
            {
                return;
            }

            for (int i = 0; i < BuyKeys.Length && i < Progression.Count; i++)
            {
                if (keyboard[BuyKeys[i]].wasPressedThisFrame)
                {
                    TryBuy(i);
                    return;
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

