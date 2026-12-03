using UnityEngine;
using UnityEngine.InputSystem;

namespace Puppeteers
{
    /// <summary>
    /// Ввод через Input System (Action Map, заданный в коде).
    /// Публичный интерфейс намеренно оставлен прежним: геймплейный код читает поля после Poll().
    /// Новые поля (Ranged*) появятся в бою по ГДД: ПКМ — дальняя атака.
    /// </summary>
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
        public static bool RangedHeld;
        public static bool RangedPressed;
        public static bool RangedReleased;
        public static bool ParryPressed;
        public static bool DodgePressed;
        public static bool HealPressed;
        public static bool InteractPressed;
        public static bool PausePressed;
        public static bool MapPressed;
        public static bool LanguagePressed;
        public static bool DebugPressed;
        public static bool RestartPressed;
        public static bool AnyKey;

        static InputActionMap map;
        static InputAction move;
        static InputAction jump;
        static InputAction light;
        static InputAction heavy;
        static InputAction ranged;
        static InputAction parry;
        static InputAction dodge;
        static InputAction heal;
        static InputAction interact;
        static InputAction pause;
        static InputAction mapAction;
        static InputAction language;
        static InputAction debug;
        static InputAction restart;
        static bool ready;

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

        /// <summary>Сброс статики при входе в Play mode без domain reload.</summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            ready = false;
            map = null;
            mapAction = null;
            MapPressed = false;
        }

        static void EnsureReady()
        {
            if (ready)
            {
                return;
            }

            ready = true;
            map = new InputActionMap("Game");

            move = map.AddAction("Move", InputActionType.Value, expectedControlLayout: "Vector2");
            move.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/w")
                .With("Down", "<Keyboard>/s")
                .With("Left", "<Keyboard>/a")
                .With("Right", "<Keyboard>/d");
            move.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/upArrow")
                .With("Down", "<Keyboard>/downArrow")
                .With("Left", "<Keyboard>/leftArrow")
                .With("Right", "<Keyboard>/rightArrow");

            jump = map.AddAction("Jump", InputActionType.Button);
            jump.AddBinding("<Keyboard>/space");

            // Лёгкая атака: ЛКМ (по ГДД), плюс привычные J/Z как альтернатива.
            light = map.AddAction("Light", InputActionType.Button);
            light.AddBinding("<Mouse>/leftButton");
            light.AddBinding("<Keyboard>/j");
            light.AddBinding("<Keyboard>/z");

            // Тяжёлая атака: F, плюс старые K/X.
            heavy = map.AddAction("Heavy", InputActionType.Button);
            heavy.AddBinding("<Keyboard>/f");
            heavy.AddBinding("<Keyboard>/k");
            heavy.AddBinding("<Keyboard>/x");

            ranged = map.AddAction("Ranged", InputActionType.Button);
            ranged.AddBinding("<Mouse>/rightButton");

            parry = map.AddAction("Parry", InputActionType.Button);
            parry.AddBinding("<Keyboard>/q");
            parry.AddBinding("<Keyboard>/l");
            parry.AddBinding("<Keyboard>/c");

            dodge = map.AddAction("Dodge", InputActionType.Button);
            dodge.AddBinding("<Keyboard>/leftShift");
            dodge.AddBinding("<Keyboard>/rightShift");
            dodge.AddBinding("<Keyboard>/v");

            heal = map.AddAction("Heal", InputActionType.Button);
            heal.AddBinding("<Keyboard>/r");
            heal.AddBinding("<Keyboard>/h");

            interact = map.AddAction("Interact", InputActionType.Button);
            interact.AddBinding("<Keyboard>/e");

            pause = map.AddAction("Pause", InputActionType.Button);
            pause.AddBinding("<Keyboard>/escape");

            // Карта зала: M или Select/Back геймпада. F не используем — это тяжёлая атака.
            mapAction = map.AddAction("Map", InputActionType.Button);
            mapAction.AddBinding("<Keyboard>/m");
            mapAction.AddBinding("<Gamepad>/select");

            language = map.AddAction("Language", InputActionType.Button);
            language.AddBinding("<Keyboard>/f1");

            debug = map.AddAction("Debug", InputActionType.Button);
            debug.AddBinding("<Keyboard>/f3");

            restart = map.AddAction("Restart", InputActionType.Button);
            restart.AddBinding("<Keyboard>/f5");

            map.Enable();
        }

        public static void Poll()
        {
            EnsureReady();

            Vector2 m = move.ReadValue<Vector2>();
            MoveX = Mathf.Abs(m.x) < 0.125f ? 0f : Mathf.Clamp(m.x, -1f, 1f);
            MoveY = Mathf.Abs(m.y) < 0.125f ? 0f : Mathf.Clamp(m.y, -1f, 1f);

            JumpHeld = jump.IsPressed();
            JumpPressed = jump.WasPressedThisFrame();
            JumpReleased = jump.WasReleasedThisFrame();

            LightPressed = light.WasPressedThisFrame();

            HeavyHeld = heavy.IsPressed();
            HeavyPressed = heavy.WasPressedThisFrame();
            HeavyReleased = heavy.WasReleasedThisFrame();

            RangedHeld = ranged.IsPressed();
            RangedPressed = ranged.WasPressedThisFrame();
            RangedReleased = ranged.WasReleasedThisFrame();

            ParryPressed = parry.WasPressedThisFrame();
            DodgePressed = dodge.WasPressedThisFrame();
            HealPressed = heal.WasPressedThisFrame();
            InteractPressed = interact.WasPressedThisFrame();
            PausePressed = pause.WasPressedThisFrame();
            MapPressed = mapAction.WasPressedThisFrame();
            LanguagePressed = language.WasPressedThisFrame();
            DebugPressed = debug.WasPressedThisFrame();
            RestartPressed = restart.WasPressedThisFrame();

            Keyboard keyboard = Keyboard.current;
            Mouse mouse = Mouse.current;
            AnyKey = (keyboard != null && keyboard.anyKey.wasPressedThisFrame)
                     || (mouse != null && (mouse.leftButton.wasPressedThisFrame
                                           || mouse.rightButton.wasPressedThisFrame
                                           || mouse.middleButton.wasPressedThisFrame));
        }

        /// <summary>
        /// Забирает нажатие Esc. Карта вызывает это, чтобы пауза не открылась в тот же кадр,
        /// когда Esc закрывает карту. Возвращает true, если Esc действительно был нажат.
        /// </summary>
        public static bool ConsumePausePressed()
        {
            if (!PausePressed)
            {
                return false;
            }

            PausePressed = false;
            return true;
        }
    }
}
