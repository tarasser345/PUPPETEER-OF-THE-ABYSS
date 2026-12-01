using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Режим съёмки кадров для презентации: запускается только с аргументом
    /// <c>-shots &lt;папка&gt;</c>, делает серию скриншотов и выходит.
    /// В обычной игре не создаётся вовсе.
    /// </summary>
    public class AutoShots : MonoBehaviour
    {
        public static string Directory;

        public static bool Requested
        {
            get { return !string.IsNullOrEmpty(Directory); }
        }

        public static void ParseCommandLine()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == "-shots")
                {
                    Directory = args[i + 1];
                    System.IO.Directory.CreateDirectory(Directory);
                    return;
                }
            }
        }

        IEnumerator Start()
        {
            yield return new WaitForSecondsRealtime(2.2f);
            yield return Shot("01_tutorial");

            // Манекен на верхнем уступе: телепорт вместо ввода.
            Move(66f, 14.2f);
            yield return new WaitForSecondsRealtime(1.8f);
            yield return Shot("02_dummy");

            // Снимаем часть здоровья, чтобы на кадре были неполные сердца.
            Hit(9);
            yield return new WaitForSecondsRealtime(0.6f);

            GameBootstrap.GoToLevel("arena");
            yield return new WaitForSecondsRealtime(2.8f);

            // Арена: встаём между врагами.
            Move(44f, 4.2f);
            yield return new WaitForSecondsRealtime(2.0f);
            yield return Shot("03_arena");

            Hit(30);
            yield return new WaitForSecondsRealtime(2.6f);
            yield return Shot("04_death");

            yield return new WaitForSecondsRealtime(0.4f);
            Debug.Log("[PUPPETEERS-SHOTS] done");
            Application.Quit(0);
        }

        static void Move(float x, float y)
        {
            PlayerController player = Game.Player;
            if (player == null)
            {
                return;
            }

            player.transform.position = new Vector3(x, y, 0f);
            CameraRig cam = Game.Camera;
            if (cam != null)
            {
                cam.SnapToTarget();
            }
        }

        static void Hit(int damage)
        {
            PlayerController player = Game.Player;
            if (player == null)
            {
                return;
            }

            player.ReceiveAttack(
                HitInfo.Make(damage, player.transform.position, Vector2.right, 3f, HitKind.Enemy), null);
        }

        IEnumerator Shot(string name)
        {
            string path = Path.Combine(Directory, name + ".png");
            ScreenCapture.CaptureScreenshot(path);
            Debug.Log("[PUPPETEERS-SHOTS] " + path);
            yield return new WaitForEndOfFrame();
            yield return new WaitForEndOfFrame();
        }
    }
}
