using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Снимает скриншоты игры без окна (batchmode с графикой) для визуальной проверки.
    /// Рендерит сцену в RenderTexture и сохраняет PNG, чтобы не зависеть от ScreenCapture.
    /// Запуск: Tools/verify_shots.ps1.
    /// </summary>
    [InitializeOnLoad]
    public static class ShotRunner
    {
        const string Marker = "[SHOT-RUNNER]";
        const string PendingKey = "potb.shots.pending";
        const int Width = 1600;
        const int Height = 900;

        static bool subscribed;
        static int stage;
        static double startedAt;

        static ShotRunner()
        {
            if (!SessionState.GetBool(PendingKey, false))
            {
                return;
            }

            if (!Application.isBatchMode)
            {
                SessionState.SetBool(PendingKey, false);
                return;
            }

            Subscribe();
        }

        static void Subscribe()
        {
            if (subscribed)
            {
                return;
            }

            subscribed = true;
            EditorApplication.update += Tick;
            Debug.Log(Marker + " armed");
        }

        public static void RunFromCommandLine()
        {
            SessionState.SetBool(PendingKey, true);
            Directory.CreateDirectory(OutFolder);
            EditorSceneManager.OpenScene("Assets/Game/Scenes/01_Tutorial.unity");
            Debug.Log(Marker + " entering play mode");
            EditorApplication.EnterPlaymode();
        }

        static string OutFolder
        {
            get { return Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Tools", "shots"); }
        }

        static void Tick()
        {
            if (!EditorApplication.isPlaying)
            {
                return;
            }

            double now = EditorApplication.timeSinceStartup;
            if (startedAt <= 0.0)
            {
                startedAt = now;
                return;
            }

            try
            {
                double elapsed = now - startedAt;

                if (stage == 0 && elapsed >= 4.2)
                {
                    Capture("01_tutorial");
                    stage = 1;
                }
                else if (stage == 1 && elapsed >= 5.0)
                {
                    GameBootstrap.GoToLevel("foyer");
                    stage = 2;
                }
                else if (stage == 2 && elapsed >= 9.0)
                {
                    Capture("02_foyer");
                    stage = 3;
                }
                else if (stage == 3 && elapsed >= 9.4)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(100f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 4;
                }
                else if (stage == 4 && elapsed >= 10.6)
                {
                    Capture("03_foyer_boss");
                    stage = 5;
                }
                else if (stage == 5 && elapsed >= 10.9)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(124f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 6;
                }
                else if (stage == 6 && elapsed >= 12.2)
                {
                    Capture("04_foyer_door");
                    stage = 7;
                }
                else if (stage == 7 && elapsed >= 13.0)
                {
                    Debug.Log(Marker + " PASS");
                    Finish(0);
                }
                else if (elapsed >= 25.0)
                {
                    Debug.LogError(Marker + " TIMEOUT");
                    Finish(2);
                }
            }
            catch (System.Exception e)
            {
                Debug.LogError(Marker + " EXCEPTION " + e.GetType().Name + ": " + e.Message);
                Finish(1);
            }
        }

        static void Capture(string name)
        {
            Camera cam = Game.Camera != null ? Game.Camera.Camera : Camera.main;
            if (cam == null)
            {
                Debug.LogError(Marker + " no camera");
                return;
            }

            var rt = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32);
            rt.Create();
            RenderTexture previous = RenderTexture.active;

            cam.targetTexture = rt;
            cam.Render();

            RenderTexture.active = rt;
            var tex = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
            tex.Apply();

            RenderTexture.active = previous;
            cam.targetTexture = null;

            File.WriteAllBytes(Path.Combine(OutFolder, name + ".png"), tex.EncodeToPNG());

            Object.DestroyImmediate(tex);
            rt.Release();
            Object.DestroyImmediate(rt);
            Debug.Log(Marker + " saved " + name);
        }

        static void Finish(int code)
        {
            EditorApplication.update -= Tick;
            SessionState.SetBool(PendingKey, false);
            Debug.Log(Marker + " finishing with " + code);
            System.Threading.Thread.Sleep(300);
            EditorApplication.Exit(code);
        }
    }
}
