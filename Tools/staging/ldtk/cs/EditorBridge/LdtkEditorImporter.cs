// Unity Editor bridge: imports .ldtk level sources and regenerates the legacy ASCII
// levels that the current LevelCatalog / LevelSceneBaker consume.
//
// Placement: copy this file, together with LDtkJson.cs, LdtkModel.cs and
// LdtkAsciiAdapter.cs, into Assets/Game/Editor/ (or any Editor assembly folder).
// Dependencies: only System + UnityEditor/UnityEngine — no Newtonsoft, no System.Text.Json.
//
// Usage:
//   * Unity menu: Tools/Puppeteers/Import LDtk Levels (ASCII)
//   * batch:      Unity.exe -batchmode -quit -projectPath <project>
//                 -executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll
//   * after import run Tools/bake_levels.ps1 (or LevelSceneBaker.BakeAll) to re-bake
//     the Tilemap+Prefab statics.
//
// Source layout: put the authored projects in Assets/Game/LevelSources/<name>.ldtk
// (the folder is outside Resources, so the raw JSON is not shipped in the build).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Puppeteers.LDtk;
using UnityEditor;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    public static class LdtkEditorImporter
    {
        public const string DefaultSourceFolder = "Assets/Game/LevelSources";
        public const string DefaultOutputFolder = "Assets/Game/Resources/Levels";

        [MenuItem("Tools/Puppeteers/Import LDtk Levels (ASCII)")]
        public static void MenuImport()
        {
            int written = ImportAll(DefaultSourceFolder, DefaultOutputFolder);
            AssetDatabase.Refresh();
            if (written > 0)
            {
                Debug.Log("LDtk import: " + written + " ASCII level file(s) regenerated. " +
                          "Run Tools/Puppeteers/Bake Levels (Tilemap + Prefab) next.");
            }
        }

        /// <summary>Batch entry point (Unity -executeMethod).</summary>
        public static void ImportAll()
        {
            int written = ImportAll(DefaultSourceFolder, DefaultOutputFolder);
            AssetDatabase.Refresh();
            if (written == 0)
            {
                Debug.LogError("LDtk import: no .ldtk files found in " + DefaultSourceFolder);
            }
        }

        /// <summary>Testable overload: returns the number of generated ASCII files.</summary>
        public static int ImportAll(string sourceFolder, string outputFolder)
        {
            if (!Directory.Exists(sourceFolder))
            {
                Debug.LogError("LDtk import: source folder missing: " + sourceFolder);
                return 0;
            }

            Directory.CreateDirectory(outputFolder);
            string[] files = Directory.GetFiles(sourceFolder, "*.ldtk", SearchOption.AllDirectories);
            Array.Sort(files, StringComparer.OrdinalIgnoreCase);

            int written = 0;
            var ids = new HashSet<string>();
            for (int i = 0; i < files.Length; i++)
            {
                string text = File.ReadAllText(files[i]);
                LdtkProject project;
                try
                {
                    project = LdtkProject.LoadFromJson(text);
                }
                catch (Exception error)
                {
                    Debug.LogError("LDtk import: cannot parse " + files[i] + ": " + error.Message);
                    continue;
                }

                if (project.JsonVersion != "1.5.3")
                {
                    Debug.LogWarning("LDtk import: " + files[i] + " jsonVersion=" + project.JsonVersion +
                                     " (maps were authored for 1.5.3; re-validate after upgrade)");
                }

                for (int l = 0; l < project.Levels.Count; l++)
                {
                    LdtkLevel level = project.Levels[l];
                    if (!ids.Add(level.Identifier))
                    {
                        Debug.LogError("LDtk import: duplicate level id '" + level.Identifier +
                                       "' in " + files[i] + " (already imported)");
                        continue;
                    }

                    string ascii = BuildAsciiText(level);
                    string target = Path.Combine(outputFolder, level.Identifier + ".txt");
                    File.WriteAllText(target, ascii, new UTF8Encoding(false));
                    written++;
                    Debug.Log("LDtk import: " + level.Identifier + " -> " + target);
                }
            }

            return written;
        }

        /// <summary>LDtk level -> LevelCatalog text format (header + ASCII rows).</summary>
        public static string BuildAsciiText(LdtkLevel level)
        {
            LdtkLevelDefData data = LdtkAsciiAdapter.BuildLevelDefData(level);
            var sb = new StringBuilder();
            sb.Append("id: ").Append(data.Id).Append('\n');
            sb.Append("name: ").Append(data.NameKey).Append('\n');
            sb.Append("next: ").Append(data.NextLevel).Append('\n');
            sb.Append("background: ").Append(data.Background).Append('\n');
            sb.Append("camera: ").Append(data.CameraSize.ToString("0.0##", CultureInfo.InvariantCulture)).Append('\n');
            sb.Append("---\n");
            for (int i = 0; i < data.Rows.Length; i++)
            {
                sb.Append(data.Rows[i]).Append('\n');
            }

            return sb.ToString();
        }
    }
}
