using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Биомная тема локации: 8 наборов тайлов (env/tiles/&lt;biome&gt;/wall|top) и
    /// безопасный откат на старые env/wall, env/plank, если файлов ещё нет.
    /// Цвета запечены в сами тайлы, поэтому для новых наборов тинт белый.
    /// </summary>
    public static class BiomeTheme
    {
        public static string BiomeFor(string levelId)
        {
            switch (levelId)
            {
                case "opera": return "opera";
                case "circus": return "circus";
                case "trial": return "trial";
                case "workshop": return "workshop";
                case "ice": return "ice";
                case "corridor": return "corridor";
                case "cabinet": return "cabinet";
                case "tutorial":
                case "arena":
                case "foyer":
                default:
                    return "theatre";
            }
        }

        static bool HasSprite(string path)
        {
            return Resources.Load<Texture2D>("Art/" + path) != null;
        }

        public static bool HasTileSet(string levelId)
        {
            string b = BiomeFor(levelId);
            return HasSprite("env/tiles/" + b + "/wall") && HasSprite("env/tiles/" + b + "/top");
        }

        public static string WallSprite(string levelId)
        {
            return HasTileSet(levelId) ? "env/tiles/" + BiomeFor(levelId) + "/wall" : "env/wall";
        }

        public static string TopSprite(string levelId)
        {
            return HasTileSet(levelId) ? "env/tiles/" + BiomeFor(levelId) + "/top" : "env/plank";
        }

        public static string PlatformSprite(string levelId)
        {
            return TopSprite(levelId);
        }

        public static string HazardSprite(string levelId)
        {
            return "env/spikes";
        }

        public static Color WallTint(string levelId)
        {
            return HasTileSet(levelId) ? Color.white : LegacyStaticTint(levelId, false);
        }

        public static Color TopTint(string levelId)
        {
            return HasTileSet(levelId) ? Color.white : LegacyStaticTint(levelId, true);
        }

        public static Color PlatformTint(string levelId)
        {
            return TopTint(levelId);
        }

        public static Color HazardTint(string levelId)
        {
            return Color.white;
        }

        /// <summary>Старые тинты: используются только на fallback-тайлах без своего набора.</summary>
        static Color LegacyStaticTint(string levelId, bool plank)
        {
            switch (levelId)
            {
                case "ice":
                    return plank ? new Color(0.82f, 0.90f, 1f) : new Color(0.62f, 0.80f, 1f);
                case "corridor":
                    return plank ? new Color(0.78f, 0.70f, 0.62f) : new Color(0.54f, 0.47f, 0.42f);
                case "cabinet":
                    return plank ? new Color(0.94f, 0.82f, 0.62f) : new Color(0.70f, 0.56f, 0.38f);
                default:
                    return plank ? new Color(0.86f, 0.82f, 0.78f) : new Color(0.48f, 0.50f, 0.56f);
            }
        }
    }
}
