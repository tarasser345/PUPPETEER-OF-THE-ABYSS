// Converts parsed LDtk data into the shapes used by the current game pipeline:
//   * LevelDef-compatible metadata + ASCII rows (fallback path for LevelCatalog);
//   * a flat list of entity placements (primary path for LevelBuilder).
// No UnityEngine dependency: this file can be unit-tested with dotnet during staging.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Puppeteers.LDtk
{
    /// <summary>Plain LevelDef payload; the Unity bridge copies it into Puppeteers.LevelDef.</summary>
    public sealed class LdtkLevelDefData
    {
        public string Id = "";
        public string NameKey = "";
        public string NextLevel = "";
        public string Background = "hall";
        public string BackgroundId = "";
        public string MusicId = "";
        public float CameraSize = 7.4f;
        public bool Hub;
        public int Width;
        public int Height;
        public string[] Rows = new string[0];
    }

    public sealed class LdtkMappedEntity
    {
        public string Identifier = "";
        public int CellX;
        public int CellY;
        public float WorldX;
        public float WorldY;
        public string LegacyChar = "";
        public string Kind = "";        // enemy kind
        public string BossId = "";      // boss id
        public string Next = "";        // door next level
        public string Gate = "";        // door / trial gate progression gate
        public string PosterId = "";    // poster id
        public string PlaybillId = "";  // playbill id
        public string TutorialKey = ""; // tutorial zone key
        public int Wave;                // trial wave (0 = static)
        public int Waves;               // trial arena wave count
        public LdtkEntity Source;
    }

    public static class LdtkAsciiAdapter
    {
        public const int Solid = 1;
        public const int Platform = 2;
        public const int Hazard = 3;

        public static string EntityChar(LdtkEntity entity)
        {
            switch (entity.Identifier)
            {
                case "player_spawn":
                    return "P";
                case "enemy":
                    if (entity.FieldInt("wave") > 0)
                    {
                        return null;
                    }

                    switch (entity.FieldString("kind"))
                    {
                        case "Grunt": return "a";
                        case "Executioner": return "b";
                        case "Guard": return "g";
                        case "Dummy": return "d";
                    }

                    return "a";
                case "boss":
                    switch (entity.FieldString("id"))
                    {
                        case "boss.usher": return "K";
                        case "boss.richter": return "R";
                        case "boss.bonnie": return "B";
                    }

                    return "K";
                case "checkpoint":
                    return "L";
                case "door":
                    if (entity.FieldString("next") == "end")
                    {
                        return "X";
                    }

                    // The legacy builder only understands one door per level; the
                    // second hub door is LDtk-only.
                    if (entity.FieldString("next") == "circus")
                    {
                        return null;
                    }

                    return "D";
                case "playbill":
                    return "G";
                case "spotlight":
                    return "S";
                case "curtain":
                    return "V";
                case "trial_gate":
                    return "Q";
                case "bow_spot":
                    return "Y";
                case "trap":
                    return "m";
                case "tutorial_zone":
                    return TutorialZoneChar(entity.FieldString("key"));
                case "trial_arena":
                    return "W";
                case "decor":
                    return DecorChar(entity.FieldString("kind"));
                default:
                    return null; // posters are placed by PosterWall in the current pipeline
            }
        }

        /// <summary>Static decor kinds -> legacy LevelBuilder characters.</summary>
        public static string DecorChar(string kind)
        {
            switch (kind)
            {
                case "Wardrobe": return "w";
                case "Chandelier": return "z";
                case "Portiere": return "C";
                case "Pillar": return "p";
                case "LightPool": return "o";
                case "Rope": return "r";
                case "Desk": return "T";
                case "Trader": return "N";
                default: return null;
            }
        }

        static string TutorialZoneChar(string key)
        {
            switch (key)
            {
                case "tut.move": return "1";
                case "tut.jump": return "2";
                case "tut.wall": return "3";
                case "tut.combo": return "4";
                case "tut.ranged": return "5";
                case "tut.parry": return "6";
                case "tut.dodge": return "7";
                case "tut.door": return "8";
                case "tut.dummy": return "9";
                default: return null;
            }
        }

        public static string[] BuildRows(LdtkLevel level)
        {
            int width = level.CellWidth;
            int height = level.CellHeight;
            var rows = new string[height];
            for (int y = 0; y < height; y++)
            {
                var sb = new StringBuilder(width);
                for (int x = 0; x < width; x++)
                {
                    switch (level.CellValue(x, y))
                    {
                        case Solid: sb.Append('#'); break;
                        case Platform: sb.Append('='); break;
                        case Hazard: sb.Append('^'); break;
                        default: sb.Append('.'); break;
                    }
                }

                rows[y] = sb.ToString();
            }

            LdtkLayer entities = level.EntitiesLayer;
            if (entities != null)
            {
                for (int i = 0; i < entities.Entities.Count; i++)
                {
                    LdtkEntity entity = entities.Entities[i];
                    string ch = EntityChar(entity);
                    if (string.IsNullOrEmpty(ch))
                    {
                        continue;
                    }

                    int x = entity.GridX;
                    int y = entity.GridY;
                    if (x < 0 || x >= width || y < 0 || y >= height)
                    {
                        continue;
                    }

                    char[] row = rows[y].ToCharArray();
                    row[x] = ch[0];
                    rows[y] = new string(row);
                }
            }

            return rows;
        }

        /// <summary>Legacy Background field value (ParallaxBackdrop keys off the level id).</summary>
        public static string LegacyBackground(string levelId)
        {
            return levelId == "tutorial" ? "backstage" : "hall";
        }

        public static LdtkLevelDefData BuildLevelDefData(LdtkLevel level)
        {
            var data = new LdtkLevelDefData
            {
                Id = level.Identifier,
                NameKey = level.FieldString("name", "level." + level.Identifier),
                NextLevel = level.FieldString("nextLevel"),
                Background = LegacyBackground(level.Identifier),
                BackgroundId = level.FieldString("backgroundId"),
                MusicId = level.FieldString("musicId"),
                CameraSize = level.FieldFloat("cameraSize", 7.4f),
                Hub = level.FieldBool("hub"),
                Width = level.CellWidth,
                Height = level.CellHeight,
                Rows = BuildRows(level)
            };
            if (data.NextLevel == "none")
            {
                data.NextLevel = "";
            }

            return data;
        }

        public static List<LdtkMappedEntity> BuildEntities(LdtkLevel level)
        {
            var result = new List<LdtkMappedEntity>();
            LdtkLayer layer = level.EntitiesLayer;
            if (layer == null)
            {
                return result;
            }

            for (int i = 0; i < layer.Entities.Count; i++)
            {
                LdtkEntity entity = layer.Entities[i];
                level.CellFloor(entity.GridX, entity.GridY, out float wx, out float wy);
                result.Add(new LdtkMappedEntity
                {
                    Identifier = entity.Identifier,
                    CellX = entity.GridX,
                    CellY = entity.GridY,
                    WorldX = wx,
                    WorldY = wy,
                    LegacyChar = EntityChar(entity) ?? "",
                    Kind = entity.FieldString("kind"),
                    BossId = entity.FieldString("id"),
                    Next = entity.FieldString("next"),
                    Gate = entity.FieldString("gate"),
                    PosterId = entity.FieldString("id"),
                    PlaybillId = entity.FieldString("id"),
                    TutorialKey = entity.FieldString("key"),
                    Wave = entity.FieldInt("wave"),
                    Waves = entity.FieldInt("waves"),
                    Source = entity
                });            }

            return result;
        }

        /// <summary>Debug helper: dump parsed IntGrid + entities as text.</summary>
        public static string Dump(LdtkLevel level)
        {
            var sb = new StringBuilder();
            sb.AppendLine("# " + level.Identifier + " " + level.CellWidth + "x" + level.CellHeight);
            string[] rows = BuildRows(level);
            for (int i = 0; i < rows.Length; i++)
            {
                sb.AppendLine(rows[i]);
            }

            List<LdtkMappedEntity> entities = BuildEntities(level);
            for (int i = 0; i < entities.Count; i++)
            {
                LdtkMappedEntity e = entities[i];
                sb.AppendLine(string.Format(CultureInfo.InvariantCulture, "  {0} @ {1},{2} -> world {3:0.0},{4:0.0} {5}",
                    e.Identifier, e.CellX, e.CellY, e.WorldX, e.WorldY, e.LegacyChar));
            }

            return sb.ToString();
        }
    }
}
