using UnityEngine;

namespace Puppeteers
{
    /// <summary>Ссылки на подсистемы текущей сцены. Одна точка доступа — Game.Ctx.</summary>
    public sealed class GameContext
    {
        public GameBootstrap Boot;
        public Transform World;
        public LevelDef Def;
        public LevelRuntime Level;
        public PlayerController Player;
        public CameraRig Camera;
        public LightingRig Lighting;
        public Hud Hud;
        public GameAudio Audio;
        public TimeFx Time;
        public ScreenFade Fade;
        public PauseMenu Pause;
    }

    /// <summary>Глобальный доступ к подсистемам (упрощает прототип; в продакшене — DI).</summary>
    public static class Game
    {
        public static GameContext Ctx;

        public static bool Ready
        {
            get { return Ctx != null && Ctx.Player != null; }
        }

        public static PlayerController Player
        {
            get { return Ctx != null ? Ctx.Player : null; }
        }

        public static LevelRuntime Level
        {
            get { return Ctx != null ? Ctx.Level : null; }
        }

        public static Hud Hud
        {
            get { return Ctx != null ? Ctx.Hud : null; }
        }

        public static GameAudio Audio
        {
            get { return Ctx != null ? Ctx.Audio : null; }
        }

        public static CameraRig Camera
        {
            get { return Ctx != null ? Ctx.Camera : null; }
        }
    }
}
