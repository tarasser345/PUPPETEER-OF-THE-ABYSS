using UnityEngine;

namespace Puppeteers
{
    /// <summary>Меню паузы (IMGUI): продолжить, начать заново, язык, выход.</summary>
    public class PauseMenu : MonoBehaviour
    {
        public bool Paused { get; private set; }

        Font font;
        GUIStyle button;
        GUIStyle title;
        Texture2D white;

        public static PauseMenu Create()
        {
            var go = new GameObject("~Pause");
            var menu = go.AddComponent<PauseMenu>();
            menu.Init();
            return menu;
        }

        void Init()
        {
            white = new Texture2D(1, 1, TextureFormat.RGBA32, false);
            white.SetPixel(0, 0, Color.white);
            white.Apply();

            try
            {
                font = Font.CreateDynamicFontFromOSFont(new string[] { "Segoe UI", "Tahoma", "Verdana", "Arial" }, 30);
            }
            catch (System.Exception)
            {
                font = null;
            }

            title = new GUIStyle();
            button = new GUIStyle();
            if (font != null)
            {
                title.font = font;
                button.font = font;
            }

            title.fontSize = 46;
            title.alignment = TextAnchor.MiddleCenter;
            title.normal.textColor = Palette.Bone;
            button.fontSize = 28;
            button.alignment = TextAnchor.MiddleCenter;
            button.normal.textColor = Palette.Candle;
        }

        void Update()
        {
            if (Game.Ctx == null || Game.Ctx.Player == null)
            {
                return;
            }

            if (GameInput.PausePressed && !Game.Ctx.Player.IsDead)
            {
                SetPaused(!Paused);
            }
        }

        public void SetPaused(bool paused)
        {
            Paused = paused;
            TimeFx.Suspended = paused;
        }

        void OnGUI()
        {
            if (!Paused)
            {
                return;
            }

            float scale = Screen.height / 1080f;
            GUI.matrix = Matrix4x4.TRS(Vector3.zero, Quaternion.identity, new Vector3(scale, scale, 1f));
            GUI.depth = 5;

            float w = Screen.width / scale;
            float h = 1080f;

            Color prev = GUI.color;
            GUI.color = new Color(0.02f, 0.02f, 0.03f, 0.82f);
            GUI.DrawTexture(new Rect(0f, 0f, w, h), white);
            GUI.color = prev;

            GUI.Label(new Rect(0f, h * 0.24f, w, 80f), L.T("ui.paused"), title);

            float bw = 420f;
            float bh = 74f;
            float x = (w - bw) * 0.5f;
            float y = h * 0.4f;

            if (GUI.Button(new Rect(x, y, bw, bh), L.T("ui.resume"), button))
            {
                SetPaused(false);
            }

            if (GUI.Button(new Rect(x, y + bh + 18f, bw, bh), L.T("ui.restart"), button))
            {
                SetPaused(false);
                GameSession.ResetRun();
                GameBootstrap.RestartRun();
            }

            if (GUI.Button(new Rect(x, y + (bh + 18f) * 2f, bw, bh), L.T("ui.language"), button))
            {
                L.Toggle();
            }

            if (GUI.Button(new Rect(x, y + (bh + 18f) * 3f, bw, bh), L.T("ui.quit"), button))
            {
#if UNITY_EDITOR
                UnityEditor.EditorApplication.isPlaying = false;
#else
                Application.Quit();
#endif
            }

            GUI.Label(new Rect(0f, h - 90f, w, 40f), L.T("ui.controls"), button);
            GUI.matrix = Matrix4x4.identity;
        }

        void OnDestroy()
        {
            TimeFx.Suspended = false;
            if (white != null)
            {
                Destroy(white);
            }
        }
    }
}
