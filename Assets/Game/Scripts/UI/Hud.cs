using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// HUD: сердца-стежки (спрайты), подсказки, всплывающие надписи, заставка уровня,
    /// экран смерти и отладочная панель. Текст — IMGUI, чтобы не зависеть от TMP/uGUI.
    /// </summary>
    public class Hud : MonoBehaviour
    {
        Camera cam;
        readonly SpriteRenderer[] hearts = new SpriteRenderer[10];
        readonly float[] punch = new float[10];
        int builtHearts;

        string prompt;
        string hint;
        string popup;
        float popupTimer;
        bool dead;
        float deadTimer;
        string title;
        float titleTimer;
        float controlsTimer = 14f;
        bool showDebug;

        Font font;
        GUIStyle stylePrompt;
        GUIStyle stylePopup;
        GUIStyle styleTitle;
        GUIStyle styleSmall;
        Texture2D white;

        public static Hud Create(Camera cam)
        {
            var go = new GameObject("~Hud");
            var hud = go.AddComponent<Hud>();
            hud.cam = cam;
            hud.Init();
            return hud;
        }

        void Init()
        {
            white = new Texture2D(1, 1, TextureFormat.RGBA32, false);
            white.SetPixel(0, 0, Color.white);
            white.Apply();

            try
            {
                font = Font.CreateDynamicFontFromOSFont(new string[] { "Segoe UI", "Tahoma", "Verdana", "Arial" }, 32);
            }
            catch (System.Exception)
            {
                font = null;
            }

            if (font == null)
            {
                try
                {
                    font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                }
                catch (System.Exception)
                {
                    font = null;
                }
            }

            stylePrompt = MakeStyle(28, TextAnchor.MiddleCenter, Palette.Candle);
            stylePopup = MakeStyle(46, TextAnchor.MiddleCenter, Palette.Candle);
            styleTitle = MakeStyle(54, TextAnchor.MiddleCenter, Palette.Bone);
            styleSmall = MakeStyle(20, TextAnchor.MiddleCenter, new Color(0.78f, 0.74f, 0.68f, 0.85f));
        }

        GUIStyle MakeStyle(int size, TextAnchor anchor, Color color)
        {
            var s = new GUIStyle();
            if (font != null)
            {
                s.font = font;
            }

            s.fontSize = size;
            s.alignment = anchor;
            s.wordWrap = true;
            s.richText = false;
            s.normal.textColor = color;
            s.padding = new RectOffset(8, 8, 6, 6);
            return s;
        }

        // ------------------------------------------------------------------ Публичные вызовы
        public void SetPrompt(string text)
        {
            prompt = text;
        }

        public void SetHint(string text)
        {
            hint = text;
        }

        public void Popup(string key)
        {
            popup = L.T(key);
            popupTimer = 1.5f;
        }

        public void ShowDeath()
        {
            dead = true;
            deadTimer = 0f;
        }

        public void HideDeath()
        {
            dead = false;
        }

        public void ShowTitle(string key)
        {
            title = L.T(key);
            titleTimer = 3f;
        }

        public void OnPlayerDamaged()
        {
            int index = Mathf.Clamp(GameSession.Pips / GameSession.PipsPerHeart, 0, hearts.Length - 1);
            punch[index] = 0.55f;
            Vfx.Flash(Palette.Wine, 0.35f);
        }

        // ------------------------------------------------------------------ Обновление
        void Update()
        {
            if (cam == null)
            {
                return;
            }

            if (popupTimer > 0f)
            {
                popupTimer -= Time.unscaledDeltaTime;
            }

            if (titleTimer > 0f)
            {
                titleTimer -= Time.unscaledDeltaTime;
            }

            if (controlsTimer > 0f)
            {
                controlsTimer -= Time.unscaledDeltaTime;
            }

            if (dead)
            {
                deadTimer += Time.unscaledDeltaTime;
            }

            if (GameInput.DebugPressed)
            {
                showDebug = !showDebug;
            }

            if (GameInput.LanguagePressed)
            {
                L.Toggle();
            }

            UpdateHearts();
        }

        void UpdateHearts()
        {
            int max = Mathf.Clamp(GameSession.MaxHearts, 1, hearts.Length);
            if (builtHearts != max)
            {
                for (int i = 0; i < hearts.Length; i++)
                {
                    if (hearts[i] != null)
                    {
                        Destroy(hearts[i].gameObject);
                        hearts[i] = null;
                    }
                }

                for (int i = 0; i < max; i++)
                {
                    var sr = Util.NewRenderer("Heart" + i, cam.transform, Sorting.Hud);
                    sr.transform.localPosition = new Vector3(0f, 0f, 0.5f);
                    hearts[i] = sr;
                }

                builtHearts = max;
            }

            float h = cam.orthographicSize;
            float w = h * cam.aspect;
            const float step = 0.62f;

            for (int i = 0; i < max; i++)
            {
                SpriteRenderer sr = hearts[i];
                if (sr == null)
                {
                    continue;
                }

                punch[i] = Mathf.MoveTowards(punch[i], 0f, Time.unscaledDeltaTime * 3.2f);

                int pips = Mathf.Clamp(GameSession.Pips - i * GameSession.PipsPerHeart, 0, GameSession.PipsPerHeart);
                sr.sprite = Art.Get("ui/heart_" + pips);
                sr.color = Color.white;

                float scale = 1f + punch[i] * 0.45f;
                sr.transform.localScale = new Vector3(scale, scale, 1f);
                sr.transform.localPosition = new Vector3(-w + 0.7f + i * step, h - 0.62f, 0.5f);
                sr.transform.localRotation = Quaternion.Euler(0f, 0f, punch[i] * -12f);
            }
        }

        // ------------------------------------------------------------------ Отрисовка
        void OnGUI()
        {
            if (cam == null)
            {
                return;
            }

            float scale = Screen.height / 1080f;
            GUI.matrix = Matrix4x4.TRS(Vector3.zero, Quaternion.identity, new Vector3(scale, scale, 1f));
            GUI.depth = 10;

            float w = Screen.width / scale;
            float h = 1080f;

            if (dead)
            {
                DrawDeath(w, h);
            }
            else
            {
                if (!string.IsNullOrEmpty(title) && titleTimer > 0f)
                {
                    float a = Mathf.Clamp01(titleTimer / 1.2f);
                    DrawTextShadow(new Rect(0f, h * 0.14f, w, 80f), title, styleTitle, new Color(0.93f, 0.88f, 0.78f, a));
                }

                if (popupTimer > 0f && !string.IsNullOrEmpty(popup))
                {
                    float a = Mathf.Clamp01(popupTimer / 0.5f);
                    DrawTextShadow(new Rect(0f, h * 0.28f, w, 70f), popup, stylePopup, new Color(1f, 0.89f, 0.69f, a));
                }

                if (!string.IsNullOrEmpty(prompt))
                {
                    DrawPrompt(w, h, prompt);
                }

                if (!string.IsNullOrEmpty(hint))
                {
                    float width = Mathf.Min(w * 0.55f, 820f);
                    Rect plate = new Rect(28f, h * 0.62f, width, 78f);
                    Color prev = GUI.color;
                    GUI.color = new Color(0.04f, 0.05f, 0.07f, 0.62f);
                    GUI.DrawTexture(plate, white);
                    GUI.color = prev;
                    GUI.Label(new Rect(plate.x + 18f, plate.y + 6f, plate.width - 36f, plate.height - 12f), hint, stylePrompt);
                }

                if (controlsTimer > 0f)
                {
                    float a = Mathf.Clamp01(controlsTimer / 2f) * 0.75f;
                    DrawTextShadow(new Rect(0f, h - 96f, w, 40f), L.T("ui.controls"), styleSmall, new Color(1f, 1f, 1f, a));
                }
            }

            if (showDebug)
            {
                DrawDebug(w);
            }

            GUI.matrix = Matrix4x4.identity;
        }

        void DrawPrompt(float w, float h, string text)
        {
            float width = Mathf.Min(w * 0.62f, 900f);
            float height = 96f;
            Rect plate = new Rect((w - width) * 0.5f, h - 210f, width, height);

            Sprite frame = Art.Get("ui/frame");
            if (frame != null && frame != Art.Missing)
            {
                Color prev = GUI.color;
                GUI.color = new Color(1f, 1f, 1f, 0.92f);
                GUI.DrawTexture(plate, frame.texture, ScaleMode.StretchToFill, true);
                GUI.color = prev;
            }
            else
            {
                Color prev = GUI.color;
                GUI.color = new Color(0.06f, 0.07f, 0.09f, 0.82f);
                GUI.DrawTexture(plate, white);
                GUI.color = prev;
            }

            Rect label = new Rect(plate.x + 24f, plate.y + 8f, plate.width - 48f, plate.height - 16f);
            GUI.Label(label, text, stylePrompt);
        }

        void DrawDeath(float w, float h)
        {
            float a = Mathf.Clamp01((deadTimer - 0.5f) / 1.1f);
            if (a <= 0f)
            {
                return;
            }

            DrawTextShadow(new Rect(0f, h * 0.34f, w, 100f), L.T("death.title"), styleTitle, new Color(0.86f, 0.24f, 0.2f, a));
            DrawTextShadow(new Rect(0f, h * 0.46f, w, 60f), L.T("death.hint"), styleSmall, new Color(0.8f, 0.75f, 0.7f, a));
        }

        void DrawTextShadow(Rect rect, string text, GUIStyle style, Color color)
        {
            Color prev = style.normal.textColor;
            style.normal.textColor = new Color(0f, 0f, 0f, color.a * 0.85f);
            GUI.Label(new Rect(rect.x + 3f, rect.y + 4f, rect.width, rect.height), text, style);
            style.normal.textColor = color;
            GUI.Label(rect, text, style);
            style.normal.textColor = prev;
        }

        void DrawDebug(float w)
        {
            PlayerController p = Game.Player;
            string info = string.Format(
                "FPS {0:0} | state {1} | vel {2:0.0},{3:0.0} | hearts {4}/{5} | lvl {6} | enemies {7}",
                1f / Mathf.Max(0.0001f, Time.unscaledDeltaTime),
                p != null ? p.State.ToString() : "-",
                p != null ? p.Velocity.x : 0f,
                p != null ? p.Velocity.y : 0f,
                GameSession.Pips,
                GameSession.MaxPips,
                GameSession.CurrentLevel,
                Game.Level != null ? Game.Level.Enemies.Count : 0);

            GUI.Label(new Rect(20f, 110f, w - 40f, 30f), info, styleSmall);
        }

        void OnDestroy()
        {
            if (white != null)
            {
                Destroy(white);
            }
        }
    }
}
