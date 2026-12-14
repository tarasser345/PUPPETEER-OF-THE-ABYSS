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

        /// <summary>Есть ли у биома свой полный набор wall+top (env/tiles/&lt;biome&gt;/...).</summary>
        public static bool HasTileSet(string levelId)
        {
            string b = BiomeFor(levelId);
            return HasSprite("env/tiles/" + b + "/wall") && HasSprite("env/tiles/" + b + "/top");
        }

        /// <summary>Есть ли у биома собственная текстура шипов (hazard.png).</summary>
        public static bool HasHazard(string levelId)
        {
            return HasSprite("env/tiles/" + BiomeFor(levelId) + "/hazard");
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

        /// <summary>
        /// Шипы локации: env/tiles/&lt;biome&gt;/hazard (крупные светлые шипы со свечением),
        /// если файл есть; иначе прежний env/spikes (PPU 64, P.Base — оба варианта).
        /// </summary>
        public static string HazardSprite(string levelId)
        {
            return HasHazard(levelId) ? "env/tiles/" + BiomeFor(levelId) + "/hazard" : "env/spikes";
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

        /// <summary>Цвет уже запечён в hazard.png (светлые остриё/контур/glow) → белый тинт.</summary>
        public static Color HazardTint(string levelId)
        {
            return Color.white;
        }

        /// <summary>
        /// Общая мягкая тень под верхней кромкой/платформой: env/tiles/shadow (256x64 RGBA).
        /// Возвращает null, если файла нет — вызывающий код просто не рисует тень.
        /// </summary>
        public static string ShadowSprite(string levelId)
        {
            return HasSprite("env/tiles/shadow") ? "env/tiles/shadow" : null;
        }

        /// <summary>Тёмный полупрозрачный тинт тени (умножается на белый alpha-градиент shadow.png).</summary>
        public static Color ShadowTint(string levelId)
        {
            switch (BiomeFor(levelId))
            {
                case "ice": return new Color(0.02f, 0.05f, 0.10f, 0.62f);
                case "corridor": return new Color(0.04f, 0.03f, 0.08f, 0.62f);
                case "cabinet": return new Color(0.06f, 0.03f, 0.02f, 0.62f);
                case "theatre": return new Color(0.02f, 0.05f, 0.04f, 0.62f);
                case "opera": return new Color(0.05f, 0.02f, 0.03f, 0.62f);
                case "circus": return new Color(0.06f, 0.04f, 0.025f, 0.62f);
                case "trial": return new Color(0.035f, 0.035f, 0.035f, 0.62f);
                case "workshop": return new Color(0.05f, 0.035f, 0.02f, 0.62f);
                default: return new Color(0f, 0f, 0f, 0.6f);
            }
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
