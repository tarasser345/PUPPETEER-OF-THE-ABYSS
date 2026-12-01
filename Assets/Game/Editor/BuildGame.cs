using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    /// <summary>Сборка Windows-билда из командной строки: Tools/build_windows.ps1.</summary>
    public static class BuildGame
    {
        public static void BuildWindows()
        {
            // Application.dataPath надёжнее CurrentDirectory в batchmode.
            string projectRoot = Path.GetDirectoryName(Application.dataPath);
            string outputDir = Path.Combine(projectRoot, "Builds", "Windows");
            Directory.CreateDirectory(outputDir);

            string exePath = Path.Combine(outputDir, "PuppeteersOfTheAbyss.exe");

            var options = new BuildPlayerOptions
            {
                scenes = new[]
                {
                    "Assets/Game/Scenes/01_Tutorial.unity",
                    "Assets/Game/Scenes/02_Arena.unity"
                },
                locationPathName = exePath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None
            };

            Debug.Log("[PUPPETEERS-BUILD] building to " + exePath);
            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;

            Debug.Log("[PUPPETEERS-BUILD] result=" + summary.result +
                      " errors=" + summary.totalErrors +
                      " size=" + (summary.totalSize / (1024 * 1024)) + "MB" +
                      " time=" + summary.totalTime);

            if (summary.result == BuildResult.Succeeded)
            {
                Debug.Log("[PUPPETEERS-BUILD] PASS " + exePath);
                EditorApplication.Exit(0);
            }
            else
            {
                Debug.LogError("[PUPPETEERS-BUILD] FAIL");
                EditorApplication.Exit(1);
            }
        }
    }
}
