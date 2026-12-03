using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Пауза и настройки на uGUI + TMP: продолжить, настройки (громкость, режим окна),
    /// язык, начать заново, выйти. Управление клавиатурой: W/S или стрелки — выбор,
    /// E/Enter — активировать, Esc — назад/продолжить.
    /// </summary>
    public class PauseMenu : MonoBehaviour
    {
        public bool Paused { get; private set; }

        const string VolumePref = "potb.volume";
        const string FullscreenPref = "potb.fullscreen";

        Canvas canvas;
        CanvasGroup group;
        TMP_Text titleText;
        TMP_Text hintText;
        readonly TMP_Text[] items = new TMP_Text[6];
        readonly TMP_Text[] settingsItems = new TMP_Text[3];
        TMP_Text footerText;

        bool inSettings;
        int index;
        int settingsIndex;
        float volume = 0.8f;
        bool fullscreen;

        readonly string[] menuKeys =
        {
            "ui.resume", "ui.settings", "ui.map", "ui.restart", "ui.language", "ui.quit"
        };

        public static PauseMenu Create()
        {
            var go = new GameObject("~Pause");
            var menu = go.AddComponent<PauseMenu>();
            menu.Init();
            return menu;
        }

        void Init()
        {
            volume = PlayerPrefs.GetFloat(VolumePref, 0.8f);
            fullscreen = PlayerPrefs.GetInt(FullscreenPref, 0) == 1;
            if (fullscreen)
            {
                Screen.fullScreen = true;
            }

            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(CanvasGroup));
            canvasGo.transform.SetParent(transform, false);
            canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 140;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            group = canvasGo.GetComponent<CanvasGroup>();

            Image back = NewImage("Backdrop", canvasGo.transform);
            Stretch(back.rectTransform);
            back.color = new Color(0.02f, 0.02f, 0.03f, 0.86f);

            titleText = NewText("Title", canvasGo.transform, 54f, new Color(0.93f, 0.88f, 0.78f),
                new Vector2(0f, 300f), new Vector2(1200f, 80f));

            for (int i = 0; i < items.Length; i++)
            {
                items[i] = NewText("Item" + i, canvasGo.transform, 32f, new Color(1f, 0.89f, 0.69f),
                    new Vector2(0f, 190f - i * 62f), new Vector2(1100f, 50f));
            }

            for (int i = 0; i < settingsItems.Length; i++)
            {
                settingsItems[i] = NewText("Setting" + i, canvasGo.transform, 32f, new Color(1f, 0.89f, 0.69f),
                    new Vector2(0f, 190f - i * 70f), new Vector2(1100f, 50f));
            }

            hintText = NewText("Hint", canvasGo.transform, 22f, new Color(0.82f, 0.78f, 0.72f),
                new Vector2(0f, -280f), new Vector2(1200f, 40f));

            footerText = NewText("Footer", canvasGo.transform, 20f, new Color(0.7f, 0.68f, 0.64f),
                new Vector2(0f, -330f), new Vector2(1400f, 40f));

            canvasGo.SetActive(false);
            ApplyVolume();
        }

        Image NewImage(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.raycastTarget = false;
            return image;
        }

        TMP_Text NewText(string name, Transform parent, float size, Color color, Vector2 position, Vector2 sizeDelta)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = position;
            rt.sizeDelta = sizeDelta;

            var text = go.AddComponent<TextMeshProUGUI>();
            text.fontSize = size;
            text.color = color;
            text.alignment = TextAlignmentOptions.Center;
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

        void Update()
        {
            if (Game.Ctx == null || Game.Ctx.Player == null)
            {
                return;
            }

            bool canToggle = !Game.Ctx.Player.IsDead && !CutsceneDirector.IsPlaying && !ShopUI.IsOpen
                             && !WorldMap.IsOpen && !BestiaryPanel.IsOpen;

            if (GameInput.PausePressed && canToggle)
            {
                if (inSettings)
                {
                    BackToMenu();
                }
                else
                {
                    SetPaused(!Paused);
                }

                return;
            }

            if (!Paused)
            {
                return;
            }

            Keyboard keyboard = Keyboard.current;
            if (keyboard == null)
            {
                return;
            }

            bool up = keyboard[Key.W].wasPressedThisFrame || keyboard[Key.UpArrow].wasPressedThisFrame;
            bool down = keyboard[Key.S].wasPressedThisFrame || keyboard[Key.DownArrow].wasPressedThisFrame;
            bool accept = keyboard[Key.E].wasPressedThisFrame || keyboard[Key.Enter].wasPressedThisFrame
                          || keyboard[Key.NumpadEnter].wasPressedThisFrame;
            bool left = keyboard[Key.A].wasPressedThisFrame || keyboard[Key.LeftArrow].wasPressedThisFrame;
            bool right = keyboard[Key.D].wasPressedThisFrame || keyboard[Key.RightArrow].wasPressedThisFrame;

            if (inSettings)
            {
                if (up)
                {
                    settingsIndex = (settingsIndex + settingsItems.Length - 1) % settingsItems.Length;
                }
                else if (down)
                {
                    settingsIndex = (settingsIndex + 1) % settingsItems.Length;
                }
                else if (left || right)
                {
                    if (settingsIndex == 0)
                    {
                        SetVolume(volume + (right ? 0.1f : -0.1f));
                    }
                    else if (settingsIndex == 1 && (accept || right || left))
                    {
                        ToggleFullscreen();
                    }
                }
                else if (accept)
                {
                    if (settingsIndex == 0)
                    {
                        SetVolume(volume + 0.1f);
                    }
                    else if (settingsIndex == 1)
                    {
                        ToggleFullscreen();
                    }
                    else
                    {
                        BackToMenu();
                    }
                }
            }
            else
            {
                if (up)
                {
                    index = (index + items.Length - 1) % items.Length;
                }
                else if (down)
                {
                    index = (index + 1) % items.Length;
                }
                else if (accept)
                {
                    ActivateMenu(index);
                }
            }

            Refresh();
        }

        void ActivateMenu(int i)
        {
            switch (i)
            {
                case 0:
                    SetPaused(false);
                    break;
                case 1:
                    inSettings = true;
                    settingsIndex = 0;
                    break;
                case 2:
                    // Карта открывается из паузы: сначала снимаем паузу, потом замораживаем время картой.
                    SetPaused(false);
                    if (WorldMap.Instance != null)
                    {
                        WorldMap.Instance.Open();
                    }

                    break;
                case 3:
                    SetPaused(false);
                    SaveManager.Clear();
                    GameSession.ResetRun();
                    GameBootstrap.RestartRun();
                    break;
                case 4:
                    L.Toggle();
                    break;
                case 5:
#if UNITY_EDITOR
                    UnityEditor.EditorApplication.isPlaying = false;
#else
                    Application.Quit();
#endif
                    break;
            }
        }

        public void SetPaused(bool paused)
        {
            if (paused && WorldMap.IsOpen && WorldMap.Instance != null)
            {
                WorldMap.Instance.Close();
            }

            Paused = paused;
            // Если карта открыта, время всё равно должно остаться замороженным.
            TimeFx.Suspended = paused || WorldMap.IsOpen;
            GameAudio.DuckMusic(paused ? 0.55f : 1f, 0f, 0.25f);
            canvas.gameObject.SetActive(paused);
            inSettings = false;
            index = 0;
            settingsIndex = 0;
            Refresh();
        }

        /// <summary>Открыть раздел настроек (используется также для демо-скриншотов).</summary>
        public void OpenSettings()
        {
            if (!Paused)
            {
                return;
            }

            inSettings = true;
            settingsIndex = 0;
            Refresh();
        }

        void BackToMenu()
        {
            inSettings = false;
            Refresh();
        }

        void Refresh()
        {
            if (!Paused || titleText == null)
            {
                return;
            }

            titleText.text = inSettings ? L.T("ui.settings") : L.T("ui.paused");
            hintText.text = L.T("ui.pause_hint");
            footerText.text = L.T("ui.controls");

            if (inSettings)
            {
                for (int i = 0; i < items.Length; i++)
                {
                    items[i].gameObject.SetActive(false);
                }

                settingsItems[0].text = Label(settingsIndex, 0) + L.T("ui.volume") + ": " + Mathf.RoundToInt(volume * 100f) + "%";
                settingsItems[1].text = Label(settingsIndex, 1) + L.T("ui.fullscreen") + ": " +
                                        L.T(fullscreen ? "ui.fullscreen_on" : "ui.windowed");
                settingsItems[2].text = Label(settingsIndex, 2) + L.T("ui.back");
                for (int i = 0; i < settingsItems.Length; i++)
                {
                    settingsItems[i].gameObject.SetActive(true);
                }
            }
            else
            {
                for (int i = 0; i < settingsItems.Length; i++)
                {
                    settingsItems[i].gameObject.SetActive(false);
                }

                for (int i = 0; i < items.Length; i++)
                {
                    items[i].text = Label(index, i) + L.T(menuKeys[i]);
                    items[i].gameObject.SetActive(true);
                }
            }
        }

        string Label(int selected, int i)
        {
            return selected == i ? "> " : "  ";
        }

        public void SetVolume(float value)
        {
            volume = Mathf.Clamp01(value);
            ApplyVolume();
            PlayerPrefs.SetFloat(VolumePref, volume);
            PlayerPrefs.Save();
        }

        void ApplyVolume()
        {
            AudioListener.volume = volume;
        }

        public void ToggleFullscreen()
        {
            fullscreen = !fullscreen;
            Screen.fullScreen = fullscreen;
            PlayerPrefs.SetInt(FullscreenPref, fullscreen ? 1 : 0);
            PlayerPrefs.Save();
        }
    }
}
