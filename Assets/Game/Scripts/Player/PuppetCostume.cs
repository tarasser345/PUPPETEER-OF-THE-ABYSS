using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Костюмы кукол: каждый персонаж получает свой набор частей тела
    /// (торс, руки, ноги, ступни, шарф/плащ), чтобы силуэты не повторялись.
    /// Части лежат в Resources/Art/costumes/&lt;id&gt;/ и при отсутствии
    /// автоматически подменяются базовыми player-частями.
    /// </summary>
    public static class PuppetCostume
    {
        public const string Player = "player";
        public const string BossUsher = "boss_usher";
        public const string BossRichter = "boss_richter";
        public const string BossBonnie = "boss_bonnie";
        public const string Shadow = "shadow";
        public const string FoyerUsher = "foyer_usher";
        public const string FoyerPorter = "foyer_porter";
        public const string FoyerGuard = "foyer_guard";
        public const string FoyerMirror = "foyer_mirror";
        public const string OperaConductor = "opera_conductor";
        public const string OperaViolinist = "opera_violinist";
        public const string OperaChandelier = "opera_chandelier";
        public const string CircusJuggler = "circus_juggler";
        public const string CircusStrongman = "circus_strongman";
        public const string CircusClown = "circus_clown";

        /// <summary>Костюмы, у которых намеренно нет шарфа (например, зеркальный двойник).</summary>
        static readonly string[] NoScarf = { FoyerMirror };

        public static bool HasNoScarf(string costumeId)
        {
            for (int i = 0; i < NoScarf.Length; i++)
            {
                if (NoScarf[i] == costumeId)
                {
                    return true;
                }
            }

            return false;
        }

        /// <summary>Есть ли у костюма собственные части в Resources.</summary>
        public static bool Exists(string costumeId)
        {
            if (string.IsNullOrEmpty(costumeId) || costumeId == Player)
            {
                return false;
            }

            return Resources.Load<Texture2D>("Art/costumes/" + costumeId + "/torso") != null;
        }

        /// <summary>Костюм для врага: зависит и от вида, и от локации.</summary>
        public static string ForEnemy(EnemyKind kind, string levelId)
        {
            switch (levelId)
            {
                case "opera":
                    switch (kind)
                    {
                        case EnemyKind.Executioner:
                            return OperaConductor;
                        case EnemyKind.Guard:
                            return OperaChandelier;
                        default:
                            return OperaViolinist;
                    }

                case "circus":
                    switch (kind)
                    {
                        case EnemyKind.Executioner:
                            return CircusStrongman;
                        case EnemyKind.Guard:
                            return CircusClown;
                        default:
                            return CircusJuggler;
                    }

                case "trial":
                    return kind == EnemyKind.Executioner ? FoyerPorter : FoyerGuard;

                case "tutorial":
                case "arena":
                    return Player;

                default: // foyer и прочее
                    switch (kind)
                    {
                        case EnemyKind.Executioner:
                            return FoyerPorter;
                        case EnemyKind.Guard:
                            return FoyerGuard;
                        default:
                            return FoyerUsher;
                    }
            }
        }

        /// <summary>Костюм конкретного босса.</summary>
        public static string ForBoss(string bossId)
        {
            switch (bossId)
            {
                case "boss.richter":
                    return BossRichter;
                case "boss.bonnie":
                    return BossBonnie;
                case "boss.shadow":
                    return Shadow;
                default:
                    return BossUsher;
            }
        }

        /// <summary>Путь к спрайту части костюма (без учёта fallback).</summary>
        public static string PartPath(string costumeId, string part)
        {
            return "costumes/" + costumeId + "/" + part;
        }

        /// <summary>
        /// Пока для костюма нет собственных PNG, тело всё равно отличается цветом
        /// по локации/персонажу — чтобы силуэты не сливались в одинаковую серую массу.
        /// </summary>
        public static Color FallbackTint(string costumeId)
        {
            switch (costumeId)
            {
                case BossUsher:
                    return new Color(0.80f, 0.68f, 0.48f);
                case BossRichter:
                    return new Color(0.82f, 0.76f, 0.68f);
                case BossBonnie:
                    return new Color(0.86f, 0.62f, 0.60f);
                case Shadow:
                    return new Color(0.22f, 0.24f, 0.33f);
                case FoyerUsher:
                    return new Color(0.78f, 0.66f, 0.44f);
                case FoyerPorter:
                    return new Color(0.56f, 0.42f, 0.30f);
                case FoyerGuard:
                    return new Color(0.54f, 0.58f, 0.64f);
                case FoyerMirror:
                    return new Color(0.68f, 0.80f, 0.92f);
                case OperaConductor:
                    return new Color(0.58f, 0.52f, 0.60f);
                case OperaViolinist:
                    return new Color(0.58f, 0.38f, 0.30f);
                case OperaChandelier:
                    return new Color(0.86f, 0.66f, 0.36f);
                case CircusJuggler:
                    return new Color(0.80f, 0.52f, 0.50f);
                case CircusStrongman:
                    return new Color(0.68f, 0.50f, 0.36f);
                case CircusClown:
                    return new Color(0.82f, 0.64f, 0.58f);
                default:
                    return Color.white;
            }
        }
    }
}
