using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Единые индексы слоёв. Имена слоёв проставляются редакторным скриптом
    /// (Assets/Game/Editor/ProjectSetup.cs), но код никогда не зависит от имён —
    /// только от этих констант, поэтому проект работает даже если слои ещё не созданы.
    /// </summary>
    public static class Layers
    {
        public const int Player = 8;
        public const int Enemy = 9;
        public const int Ground = 10;
        public const int OneWay = 11;
        public const int Hazard = 12;
        public const int Interact = 13;
        public const int Fx = 14;

        public static readonly int PlayerMask = 1 << Player;
        public static readonly int EnemyMask = 1 << Enemy;
        public static readonly int GroundMask = 1 << Ground;
        public static readonly int OneWayMask = 1 << OneWay;
        public static readonly int StandMask = (1 << Ground) | (1 << OneWay);
        public static readonly int HazardMask = 1 << Hazard;
        public static readonly int InteractMask = 1 << Interact;

        /// <summary>Настраивает матрицу столкновений. Вызывается один раз из GameBootstrap.</summary>
        public static void ConfigureCollisionMatrix()
        {
            // Игрок и враги не толкают друг друга физически — весь контакт идёт через хитбоксы.
            Physics2D.IgnoreLayerCollision(Player, Enemy, true);
            Physics2D.IgnoreLayerCollision(Enemy, Enemy, true);
            Physics2D.IgnoreLayerCollision(Player, Player, true);
            Physics2D.IgnoreLayerCollision(Enemy, OneWay, true);
            Physics2D.IgnoreLayerCollision(Hazard, Player, true);
            Physics2D.IgnoreLayerCollision(Hazard, Enemy, true);
            Physics2D.IgnoreLayerCollision(Interact, Player, true);
            Physics2D.IgnoreLayerCollision(Interact, Enemy, true);

            // Слой эффектов не должен ни с чем сталкиваться.
            for (int i = 0; i < 32; i++)
            {
                Physics2D.IgnoreLayerCollision(Fx, i, true);
            }
        }
    }

    /// <summary>Порядок отрисовки (sortingOrder) для всех слоёв игры.</summary>
    public static class Sorting
    {
        public const int BackdropFar = -400;
        public const int BackdropMid = -300;
        public const int DecorBack = -200;
        public const int LevelBack = -100;
        public const int Level = 0;
        public const int Enemy = 20;
        public const int EnemyFx = 25;
        public const int Player = 40;
        public const int PlayerWeapon = 45;
        public const int PlayerFx = 50;
        public const int Vfx = 60;
        public const int Lighting = 80;
        public const int Hud = 100;
    }
}
