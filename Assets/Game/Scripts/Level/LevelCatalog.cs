using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Загружает уровни из Assets/Game/Resources/Levels/*.txt.
    /// Формат: строки "key: value" до разделителя "---", затем ASCII-карта.
    /// </summary>
    public static class LevelCatalog
    {
        static Dictionary<string, LevelDef> levels;
        static List<LevelDef> ordered;

        public static IReadOnlyList<LevelDef> All
        {
            get
            {
                EnsureLoaded();
                return ordered;
            }
        }

        public static LevelDef Get(string id)
        {
            EnsureLoaded();

            LevelDef def;
            if (!string.IsNullOrEmpty(id) && levels.TryGetValue(id, out def))
            {
                return def;
            }

            if (ordered.Count > 0)
            {
                return ordered[0];
            }

            return Fallback();
        }

        public static string GuessFromScene(string sceneName)
        {
            if (string.IsNullOrEmpty(sceneName))
            {
                return "tutorial";
            }

            string lower = sceneName.ToLowerInvariant();
            if (lower.Contains("arena") || lower.Contains("stage"))
            {
                return "arena";
            }

            return "tutorial";
        }

        static void EnsureLoaded()
        {
            if (levels != null)
            {
                return;
            }

            levels = new Dictionary<string, LevelDef>();
            ordered = new List<LevelDef>();

            TextAsset[] assets = Resources.LoadAll<TextAsset>("Levels");
            for (int i = 0; i < assets.Length; i++)
            {
                LevelDef def = Parse(assets[i]);
                if (def == null)
                {
                    continue;
                }

                levels[def.Id] = def;
                ordered.Add(def);
            }

            ordered.Sort((a, b) => string.CompareOrdinal(a.Id, b.Id));
        }

        static LevelDef Parse(TextAsset asset)
        {
            if (asset == null)
            {
                return null;
            }

            return ParseText(asset.text, asset.name);
        }

        /// <summary>Разбор текста уровня. Вынесен отдельно, чтобы его можно было тестировать без Unity.</summary>
        public static LevelDef ParseText(string text, string sourceName)
        {
            if (string.IsNullOrEmpty(text))
            {
                return null;
            }

            string[] lines = text.Replace("\r\n", "\n").Replace('\r', '\n').Split('\n');
            var def = new LevelDef { SourceName = sourceName };
            int index = 0;

            for (; index < lines.Length; index++)
            {
                string line = lines[index].Trim();
                if (line == "---")
                {
                    index++;
                    break;
                }

                if (line.Length == 0 || line.StartsWith("#"))
                {
                    continue;
                }

                int colon = line.IndexOf(':');
                if (colon <= 0)
                {
                    continue;
                }

                string key = line.Substring(0, colon).Trim().ToLowerInvariant();
                string value = line.Substring(colon + 1).Trim();

                switch (key)
                {
                    case "id":
                        def.Id = value;
                        break;
                    case "name":
                        def.NameKey = value;
                        break;
                    case "next":
                        def.NextLevel = value;
                        break;
                    case "background":
                        def.Background = value;
                        break;
                    case "camera":
                        float size;
                        if (float.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out size))
                        {
                            def.CameraSize = size;
                        }

                        break;
                }
            }

            var rows = new List<string>();
            int width = 0;
            for (; index < lines.Length; index++)
            {
                string row = lines[index].TrimEnd('\r');
                if (row.Trim().Length == 0)
                {
                    if (rows.Count == 0)
                    {
                        continue;
                    }

                    rows.Add(row);
                    continue;
                }

                rows.Add(row);
                if (row.Length > width)
                {
                    width = row.Length;
                }
            }

            while (rows.Count > 0 && rows[rows.Count - 1].Trim().Length == 0)
            {
                rows.RemoveAt(rows.Count - 1);
            }

            if (rows.Count == 0 || width == 0)
            {
                return null;
            }

            for (int i = 0; i < rows.Count; i++)
            {
                rows[i] = rows[i].PadRight(width, '.');
            }

            def.Rows = rows.ToArray();
            def.Width = width;
            def.Height = rows.Count;
            return def;
        }

        static LevelDef Fallback()
        {
            return new LevelDef
            {
                Id = "tutorial",
                NameKey = "level.tutorial",
                NextLevel = "arena",
                Width = 24,
                Height = 12,
                Rows = new[]
                {
                    "........................",
                    "........................",
                    "........................",
                    "........................",
                    "........................",
                    "........................",
                    "........................",
                    "..............====......",
                    "........................",
                    "..P..........a.....D....",
                    "########################",
                    "########################"
                }
            };
        }
    }
}
