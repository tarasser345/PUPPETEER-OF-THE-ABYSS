// Compile + behaviour check for the staged LDtk loader prototype.
// Run:  dotnet run --project Tools/staging/ldtk/cs/LDtkLoaderTests
// It parses the real exported maps and cross-checks them against the ASCII export,
// so a green run proves both the JSON parser and the LDtk->game adapter work.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Puppeteers.EditorTools;

namespace Puppeteers.LDtk.Tests
{
    internal static class Program
    {
        static int failures;
        static int checks;

        static void Check(bool condition, string message)
        {
            checks++;
            if (!condition)
            {
                failures++;
                Console.WriteLine("FAIL: " + message);
            }
        }

        static int Main(string[] args)
        {
            string staging = args.Length > 0 ? args[0] : FindStaging();
            if (staging == null)
            {
                Console.WriteLine("FAIL: could not locate Tools/staging/ldtk");
                return 2;
            }

            Console.WriteLine("staging: " + staging);
            string levelsDir = Path.Combine(staging, "levels");
            string asciiDir = Path.Combine(staging, "tools", "export_ascii");

            string[] levelIds = { "tutorial", "foyer", "opera", "circus", "trial", "workshop" };
            var projects = new Dictionary<string, LdtkProject>();
            foreach (string levelId in levelIds)
            {
                string path = Path.Combine(levelsDir, levelId + ".ldtk");
                Check(File.Exists(path), "missing " + path);
                if (!File.Exists(path))
                {
                    continue;
                }

                LdtkProject project = LdtkProject.LoadFromJson(File.ReadAllText(path));
                projects[levelId] = project;
                Check(project.JsonVersion == "1.5.3", levelId + ": jsonVersion " + project.JsonVersion);
                Check(project.Levels.Count == 1, levelId + ": expected 1 level, got " + project.Levels.Count);
                if (project.Levels.Count != 1)
                {
                    continue;
                }

                LdtkLevel level = project.Levels[0];
                Check(level.Identifier == levelId, levelId + ": identifier " + level.Identifier);
                Check(level.CellWidth > 0 && level.CellHeight > 0, levelId + ": empty intgrid");
                LdtkLayer collisions = level.Collisions;
                Check(collisions != null && collisions.IntGridCsv.Length == level.CellWidth * level.CellHeight,
                    levelId + ": intGridCsv size mismatch");

                LdtkLevelDefData def = LdtkAsciiAdapter.BuildLevelDefData(level);
                Check(def.Width == level.CellWidth && def.Height == level.CellHeight,
                    levelId + ": LevelDef size mismatch");
                Check(def.NameKey.StartsWith("level."), levelId + ": name key " + def.NameKey);
                Check(def.CameraSize >= 5f && def.CameraSize <= 12f, levelId + ": camera " + def.CameraSize);
                Check(!string.IsNullOrEmpty(def.BackgroundId), levelId + ": backgroundId missing");
                Check(!string.IsNullOrEmpty(def.MusicId), levelId + ": musicId missing");

                // cross-check against the exported legacy ASCII map
                string asciiPath = Path.Combine(asciiDir, levelId + ".txt");
                if (File.Exists(asciiPath))
                {
                    string[] expected = ReadAsciiMap(asciiPath);
                    Check(expected.Length == def.Rows.Length, levelId + ": ASCII row count mismatch");
                    int rowLimit = Math.Min(expected.Length, def.Rows.Length);
                    for (int i = 0; i < rowLimit; i++)
                    {
                        if (expected[i] != def.Rows[i])
                        {
                            Check(false, levelId + ": ASCII row " + i + " differs\n  expected " +
                                        expected[i] + "\n  got      " + def.Rows[i]);
                            break;
                        }
                    }

                    Check(expected.Length == rowLimit, levelId + ": ASCII rows truncated");
                }
                else
                {
                    Check(false, levelId + ": missing ASCII export " + asciiPath);
                }

                List<LdtkMappedEntity> entities = LdtkAsciiAdapter.BuildEntities(level);
                int players = 0;
                int checkpoints = 0;
                int doors = 0;
                int bosses = 0;
                int enemies = 0;
                int decor = 0;
                int traders = 0;
                int desks = 0;
                int trialArenas = 0;
                for (int i = 0; i < entities.Count; i++)
                {
                    LdtkMappedEntity e = entities[i];
                    switch (e.Identifier)
                    {
                        case "player_spawn": players++; break;
                        case "checkpoint": checkpoints++; break;
                        case "door": doors++; break;
                        case "boss": bosses++; break;
                        case "enemy": enemies++; break;
                        case "decor":
                            decor++;
                            string kind = e.Source.FieldString("kind");
                            if (kind == "Trader")
                            {
                                traders++;
                            }
                            else if (kind == "Desk")
                            {
                                desks++;
                            }

                            Check(!string.IsNullOrEmpty(LdtkAsciiAdapter.DecorChar(kind)),
                                levelId + ": decor kind " + kind + " has no legacy char");
                            break;
                        case "trial_arena": trialArenas++; break;
                    }

                    // feet cell must be empty and supported by solid/one-way terrain
                    // (pendulum traps hang from the flies and chandeliers/ropes from the ceiling)
                    int value = level.CellValue(e.CellX, e.CellY);
                    int below = level.CellValue(e.CellX, e.CellY + 1);
                    Check(value == 0, levelId + ": " + e.Identifier + "@" + e.CellX + "," + e.CellY +
                                     " overlaps terrain (" + value + ")");
                    bool airAllowed = e.Identifier == "trap" ||
                                      (e.Identifier == "decor" &&
                                       (e.Source.FieldString("kind") == "Chandelier" ||
                                        e.Source.FieldString("kind") == "Rope"));
                    if (!airAllowed)
                    {
                        Check(below == 1 || below == 2, levelId + ": " + e.Identifier + "@" + e.CellX + "," +
                                                        e.CellY + " has no floor below (" + below + ")");
                    }
                    Check(Math.Abs(e.WorldX - (e.CellX + 0.5f)) < 0.001f, levelId + ": cell floor X");
                    Check(Math.Abs(e.WorldY - (level.CellHeight - 1 - e.CellY)) < 0.001f,
                        levelId + ": cell floor Y");
                }

                // every exported character must be understood by the current LevelBuilder
                const string legend = "#=^PabcdgKLRBSVQGmWX123456789YD" + "TNwzCpor";
                string rowChars = string.Join("", def.Rows).Replace(".", "");
                for (int i = 0; i < rowChars.Length; i++)
                {
                    Check(legend.IndexOf(rowChars[i]) >= 0,
                        levelId + ": ASCII char '" + rowChars[i] + "' is outside the LevelBuilder legend");
                }

                Check(players == 1, levelId + ": player spawn count " + players);
                Check(checkpoints >= 1, levelId + ": no checkpoints");
                Check(doors >= 1, levelId + ": no doors");
                Check(enemies >= 1, levelId + ": no enemies");
                Check(decor >= 4, levelId + ": not enough static decor (" + decor + ")");
                Check(traders == (levelId == "foyer" ? 1 : 0), levelId + ": trader count " + traders);
                // desks stand in the foyer (reception) and in the workshop (workbenches)
                int expectedDesks = levelId == "foyer" ? 1 : levelId == "workshop" ? 4 : 0;
                Check(desks == expectedDesks, levelId + ": desk count " + desks +
                                              " (expected " + expectedDesks + ")");
                Check(trialArenas == (levelId == "trial" ? 1 : 0), levelId + ": trial arena count " + trialArenas);
                string expectedBoss = levelId == "foyer" ? "boss.usher"
                    : levelId == "opera" ? "boss.richter"
                    : levelId == "circus" ? "boss.bonnie"
                    : levelId == "workshop" ? "boss.puppeteer" : null;
                if (expectedBoss == null)
                {
                    Check(bosses == 0, levelId + ": unexpected boss");
                }
                else
                {
                    Check(bosses == 1, levelId + ": boss count " + bosses);
                    bool found = false;
                    for (int i = 0; i < entities.Count; i++)
                    {
                        if (entities[i].Identifier == "boss" && entities[i].BossId == expectedBoss)
                        {
                            found = true;
                        }
                    }

                    Check(found, levelId + ": expected boss " + expectedBoss);
                }

                string expectedPlaybill = levelId == "foyer" ? "playbill.foyer"
                    : levelId == "opera" ? "playbill.opera"
                    : levelId == "circus" ? "playbill.circus"
                    : levelId == "workshop" ? "playbill.workshop" : null;
                if (expectedPlaybill != null)
                {
                    bool foundPlaybill = false;
                    for (int i = 0; i < entities.Count; i++)
                    {
                        if (entities[i].Identifier == "playbill" && entities[i].PlaybillId == expectedPlaybill)
                        {
                            foundPlaybill = true;
                        }
                    }

                    Check(foundPlaybill, levelId + ": expected playbill " + expectedPlaybill);
                }

                // game-side bridge: LevelDef stays binary compatible with the current pipeline
                LevelDef gameDef = LdtkLevelDefBridge.Create(level);
                Check(gameDef.Id == levelId, levelId + ": bridge id");
                Check(gameDef.Width == level.CellWidth, levelId + ": bridge width");
                Check(gameDef.Rows.Length == level.CellHeight, levelId + ": bridge rows");

                Console.WriteLine(string.Format(CultureInfo.InvariantCulture,
                    "  {0,-8} {1,3}x{2,-2} entities={3,-2} player={4} checkpoints={5} doors={6} bosses={7} " +
                    "ASCII rows match", levelId, def.Width, def.Height, entities.Count, players,
                    checkpoints, doors, bosses));
            }

            // world project
            string worldPath = Path.Combine(levelsDir, "puppeteers_of_the_abyss.ldtk");
            Check(File.Exists(worldPath), "missing world project");
            if (File.Exists(worldPath))
            {
                LdtkProject world = LdtkProject.LoadFromJson(File.ReadAllText(worldPath));
                Check(world.Levels.Count == 6, "world project should hold 6 levels, got " + world.Levels.Count);
                for (int i = 0; i < levelIds.Length; i++)
                {
                    Check(world.FindLevel(levelIds[i]) != null,
                        "world project misses level " + levelIds[i]);
                }

                Console.WriteLine("  world    " + world.Levels.Count + " levels, layout=" + world.WorldLayout);
            }

            // editor bridge: .ldtk -> ASCII must be byte-identical to the Python export
            string tempRoot = Path.Combine(Path.GetTempPath(), "puppeteers_ldtk_import_test");
            string tempSource = Path.Combine(tempRoot, "sources");
            string tempOutput = Path.Combine(tempRoot, "levels");
            try
            {
                if (Directory.Exists(tempRoot))
                {
                    Directory.Delete(tempRoot, true);
                }

                Directory.CreateDirectory(tempSource);
                for (int i = 0; i < levelIds.Length; i++)
                {
                    File.Copy(Path.Combine(levelsDir, levelIds[i] + ".ldtk"),
                        Path.Combine(tempSource, levelIds[i] + ".ldtk"));
                }

                int written = LdtkEditorImporter.ImportAll(tempSource, tempOutput);
                Check(written == levelIds.Length, "editor importer wrote " + written + " files");
                for (int i = 0; i < levelIds.Length; i++)
                {
                    string generated = Path.Combine(tempOutput, levelIds[i] + ".txt");
                    string expected = Path.Combine(asciiDir, levelIds[i] + ".txt");
                    Check(File.Exists(generated), "editor importer missed " + levelIds[i] + ".txt");
                    if (File.Exists(generated) && File.Exists(expected))
                    {
                        Check(File.ReadAllText(generated) == File.ReadAllText(expected),
                            "editor importer output differs from Python export for " + levelIds[i]);
                    }
                }

                Console.WriteLine("  editor   .ldtk -> ASCII importer matches Python export (6 levels)");
            }
            finally
            {
                if (Directory.Exists(tempRoot))
                {
                    Directory.Delete(tempRoot, true);
                }
            }

            // malformed JSON must fail cleanly
            bool threw = false;
            try
            {
                LdtkProject.LoadFromJson("{\"levels\": [ ");
            }
            catch (FormatException)
            {
                threw = true;
            }

            Check(threw, "parser accepted malformed JSON");

            Console.WriteLine();
            Console.WriteLine(failures == 0
                ? "LDtk loader prototype: PASS (" + checks + " checks)"
                : "LDtk loader prototype: FAIL (" + failures + " of " + checks + " checks)");
            return failures == 0 ? 0 : 1;
        }

        static string[] ReadAsciiMap(string path)
        {
            string[] lines = File.ReadAllLines(path);
            int separator = Array.IndexOf(lines, "---");
            if (separator < 0)
            {
                return new string[0];
            }

            var rows = new List<string>();
            for (int i = separator + 1; i < lines.Length; i++)
            {
                if (lines[i].Trim().Length == 0)
                {
                    continue;
                }

                rows.Add(lines[i]);
            }

            return rows.ToArray();
        }

        static string FindStaging()
        {
            string dir = AppContext.BaseDirectory;
            for (int i = 0; i < 10 && !string.IsNullOrEmpty(dir); i++)
            {
                string candidate = Path.Combine(dir, "levels", "tutorial.ldtk");
                if (File.Exists(candidate))
                {
                    return dir;
                }

                string parent = Path.GetDirectoryName(dir.TrimEnd(Path.DirectorySeparatorChar,
                    Path.AltDirectorySeparatorChar));
                if (string.IsNullOrEmpty(parent) || parent == dir)
                {
                    break;
                }

                dir = parent;
            }

            // fallback: walk up from the repo root
            dir = Directory.GetCurrentDirectory();
            for (int i = 0; i < 10 && !string.IsNullOrEmpty(dir); i++)
            {
                string candidate = Path.Combine(dir, "Tools", "staging", "ldtk");
                if (Directory.Exists(candidate))
                {
                    return candidate;
                }

                DirectoryInfo parent = Directory.GetParent(dir);
                if (parent == null)
                {
                    break;
                }

                dir = parent.FullName;
            }

            return null;
        }
    }
}
