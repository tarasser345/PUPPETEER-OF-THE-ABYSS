using UnityEngine;

namespace Puppeteers
{
    /// <summary>Ввод с клавиатуры. Legacy Input Manager: не требует пакета Input System.</summary>
    public static class GameInput
    {
        public static float MoveX;
        public static float MoveY;
        public static bool JumpHeld;
        public static bool JumpPressed;
        public static bool JumpReleased;
        public static bool LightPressed;
        public static bool HeavyHeld;
        public static bool HeavyPressed;
        public static bool HeavyReleased;
        public static bool ParryPressed;
        public static bool DodgePressed;
        public static bool InteractPressed;
        public static bool PausePressed;
        public static bool LanguagePressed;
        public static bool DebugPressed;
        public static bool RestartPressed;
        public static bool AnyKey;

        public static bool Left
        {
            get { return MoveX < -0.1f; }
        }

        public static bool Right
        {
            get { return MoveX > 0.1f; }
        }

        public static bool Down
        {
            get { return MoveY < -0.1f; }
        }

        public static void Poll()
        {
            float x = 0f;
            if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow))
            {
                x -= 1f;
            }

            if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow))
            {
                x += 1f;
            }

            float y = 0f;
            if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow))
            {
                y -= 1f;
            }

            if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow))
            {
                y += 1f;
            }

            MoveX = x;
            MoveY = y;

            JumpHeld = Input.GetKey(KeyCode.Space);
            JumpPressed = Input.GetKeyDown(KeyCode.Space);
            JumpReleased = Input.GetKeyUp(KeyCode.Space);

            LightPressed = Input.GetKeyDown(KeyCode.J) || Input.GetKeyDown(KeyCode.Z);
            HeavyHeld = Input.GetKey(KeyCode.K) || Input.GetKey(KeyCode.X);
            HeavyPressed = Input.GetKeyDown(KeyCode.K) || Input.GetKeyDown(KeyCode.X);
            HeavyReleased = Input.GetKeyUp(KeyCode.K) || Input.GetKeyUp(KeyCode.X);

            ParryPressed = Input.GetKeyDown(KeyCode.L) || Input.GetKeyDown(KeyCode.C);
            DodgePressed = Input.GetKeyDown(KeyCode.LeftShift) || Input.GetKeyDown(KeyCode.RightShift) || Input.GetKeyDown(KeyCode.V);
            InteractPressed = Input.GetKeyDown(KeyCode.E);
            PausePressed = Input.GetKeyDown(KeyCode.Escape);
            LanguagePressed = Input.GetKeyDown(KeyCode.F1);
            DebugPressed = Input.GetKeyDown(KeyCode.F3);
            RestartPressed = Input.GetKeyDown(KeyCode.F5);
            AnyKey = Input.anyKeyDown;
        }
    }
}
