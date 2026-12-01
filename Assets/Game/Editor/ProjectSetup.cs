using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Автонастройка проекта при первом открытии: имена слоёв, сцены, build settings, Player Settings.
    /// Всё, что Unity обычно хранит в бинарных/yaml-настройках, делается через API — без ручных .asset-файлов.
    /// </summary>
    [InitializeOnLoad]
    public static class ProjectSetup
    {
        const string ScenesFolder = "Assets/Game/Scenes";
        const string TutorialScene = ScenesFolder + "/01_Tutorial.unity";
        const string ArenaScene = ScenesFolder + "/02_Arena.unity";

        static readonly string[] LayerNames =
        {
            "Player",   // 8
            "Enemy",    // 9
            "Ground",   // 10
            "OneWay",   // 11
            "Hazard",   // 12
            "Interact", // 13
            "Fx"        // 14
        };

        static ProjectSetup()
        {
            EditorApplication.delayCall += TryAutoSetup;
        }

        static void TryAutoSetup()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                return;
            }

            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
            {
                EditorApplication.delayCall += TryAutoSetup;
                return;
            }

            if (SessionState.GetBool("potb.setup.done", false))
            {
                return;
            }

            int attempts = SessionState.GetInt("potb.setup.attempts", 0);
            SessionState.SetInt("potb.setup.attempts", attempts + 1);
            Run(false);

            // Сцены могли не создаться, если AssetDatabase ещё не готов — до трёх попыток.
            if (ScenesMissing() && attempts < 2)
            {
                EditorApplication.delayCall += TryAutoSetup;
                return;
            }

            SessionState.SetBool("potb.setup.done", true);
        }

        static bool ScenesMissing()
        {
            return !File.Exists(TutorialScene) || !File.Exists(ArenaScene);
        }

        [MenuItem("Tools/Puppeteers/Setup Project (layers, scenes, settings)", false, 1)]
        public static void SetupMenu()
        {
            Run(true);
        }

        /// <summary>Точка входа для Unity в batchmode (Tools/verify_unity.ps1).</summary>
        public static void RunBatchSetup()
        {
            Run(true);
            bool ok = !ScenesMissing();
            Debug.Log(ok ? "[Puppeteers] BATCH OK" : "[Puppeteers] BATCH FAILED: scenes not created");
        }

        [MenuItem("Tools/Puppeteers/Open Tutorial Scene", false, 20)]
        public static void OpenTutorial()
        {
            OpenOrCreate(TutorialScene);
        }

        [MenuItem("Tools/Puppeteers/Open Arena Scene", false, 21)]
        public static void OpenArena()
        {
            OpenOrCreate(ArenaScene);
        }

        static void OpenOrCreate(string path)
        {
            if (!File.Exists(path))
            {
                Run(true);
            }

            if (File.Exists(path))
            {
                EditorSceneManager.OpenScene(path);
            }
            else
            {
                Debug.LogWarning("[Puppeteers] Сцена не найдена: " + path + ". Создайте её через Tools → Puppeteers → Setup Project.");
            }
        }

        [MenuItem("Tools/Puppeteers/Install IDE Integration (Visual Studio)", false, 40)]
        public static void InstallIde()
        {
            UnityEditor.PackageManager.Client.Add("com.unity.ide.visualstudio");
            Debug.Log("[Puppeteers] Запрошена установка com.unity.ide.visualstudio. Проверьте Package Manager.");
        }

        public static void Run(bool force)
        {
            try
            {
                EnsureLayers();
                bool createdScenes = EnsureScenes(force);
                EnsureBuildSettings();
                EnsurePlayerSettings();
                RenderPipelineSetup.EnsureAll();
                TmpSetup.EnsureAll();
                BalanceSetup.EnsureAsset();
                AssetDatabase.SaveAssets();

                // Первый запуск: открываем обучение, чтобы Play сразу запускал игру с начала.
                if (createdScenes && File.Exists(TutorialScene))
                {
                    EditorSceneManager.OpenScene(TutorialScene);
                }

                Debug.Log("[Puppeteers] Настройка проекта завершена: слои, сцены, build settings.");
            }
            catch (System.Exception e)
            {
                Debug.LogWarning("[Puppeteers] Автонастройка не удалась: " + e.Message +
                                 "\nЗапустите вручную: Tools → Puppeteers → Setup Project.");
            }
        }

        // ------------------------------------------------------------------ Слои
        static void EnsureLayers()
        {
            Object[] assets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset");
            if (assets == null || assets.Length == 0)
            {
                Debug.LogWarning("[Puppeteers] TagManager ещё не создан — слои можно назвать позже " +
                                 "(Tools → Puppeteers → Setup Project). Игра работает и без имён: " +
                                 "слои задаются индексами в Layers.cs.");
                return;
            }

            var tagManager = new SerializedObject(assets[0]);
            SerializedProperty layers = tagManager.FindProperty("layers");
            if (layers == null || layers.arraySize < 32)
            {
                return;
            }

            bool changed = false;
            for (int i = 0; i < LayerNames.Length; i++)
            {
                int index = 8 + i;
                SerializedProperty element = layers.GetArrayElementAtIndex(index);
                if (element.stringValue != LayerNames[i])
                {
                    element.stringValue = LayerNames[i];
                    changed = true;
                }
            }

            if (changed)
            {
                tagManager.ApplyModifiedProperties();
                AssetDatabase.SaveAssets();
            }
        }

        // ------------------------------------------------------------------ Сцены
        static bool EnsureScenes(bool force)
        {
            if (!Directory.Exists(ScenesFolder))
            {
                Directory.CreateDirectory(ScenesFolder);
                AssetDatabase.Refresh();
            }

            // Решение принимаем один раз: после сохранения первой сцены активная сцена
            // уже имеет путь, и проверка «пустая ли сцена» внутри цикла сломалась бы.
            bool activeIsUntitled = string.IsNullOrEmpty(UnityEngine.SceneManagement.SceneManager.GetActiveScene().path);
            if (!force && !activeIsUntitled)
            {
                return false;
            }

            bool created = CreateSceneIfMissing(ArenaScene, "arena");
            created |= CreateSceneIfMissing(TutorialScene, "tutorial");
            return created;
        }

        static bool CreateSceneIfMissing(string path, string levelId)
        {
            if (File.Exists(path))
            {
                return false;
            }

            UnityEngine.SceneManagement.Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var go = new GameObject("GameBootstrap");
            var bootstrap = go.AddComponent<GameBootstrap>();
            bootstrap.levelId = levelId;

            EditorSceneManager.SaveScene(scene, path);
            Debug.Log("[Puppeteers] Создана сцена " + path);
            return true;
        }

        // ------------------------------------------------------------------ Build settings
        static void EnsureBuildSettings()
        {
            var list = new List<EditorBuildSettingsScene>();
            if (File.Exists(TutorialScene))
            {
                list.Add(new EditorBuildSettingsScene(TutorialScene, true));
            }

            if (File.Exists(ArenaScene))
            {
                list.Add(new EditorBuildSettingsScene(ArenaScene, true));
            }

            if (list.Count > 0)
            {
                EditorBuildSettings.scenes = list.ToArray();
            }
        }

        // ------------------------------------------------------------------ Player Settings
        static void EnsurePlayerSettings()
        {
            PlayerSettings.productName = "Puppeteers of the Abyss";
            PlayerSettings.companyName = "Puppeteers";
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
            PlayerSettings.runInBackground = true;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.visibleInBackground = true;
        }
    }
}
