using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Перевод проекта на URP 2D и настройки, которых требует ТЗ:
    /// URP-пайплайн с Renderer2D, Linear color space, новый Input System.
    /// Идемпотентно: можно вызывать сколько угодно раз.
    /// </summary>
    public static class RenderPipelineSetup
    {
        const string UrpFolder = "Assets/Game/Settings/URP";
        const string UrpAssetPath = UrpFolder + "/UniversalRP.asset";

        public static void EnsureAll()
        {
            EnsureUrpPipeline();
            EnsureLinearColorSpace();
            EnsureNewInputSystem();
        }

        static void EnsureUrpPipeline()
        {
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(UrpAssetPath);
            if (pipeline == null)
            {
                Debug.LogWarning("[Puppeteers] URP-ассет не найден: " + UrpAssetPath +
                                 ". Игра продолжит работать на Built-in, но 2D-свет недоступен.");
                return;
            }

            bool changed = false;

            if (GraphicsSettings.defaultRenderPipeline != pipeline)
            {
                GraphicsSettings.defaultRenderPipeline = pipeline;
                changed = true;
            }

            // Один и тот же пайплайн на все уровни качества — иначе Quality перетирает настройку.
            Object[] qualityAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
            if (qualityAssets != null && qualityAssets.Length > 0)
            {
                var so = new SerializedObject(qualityAssets[0]);
                SerializedProperty levels = so.FindProperty("m_QualitySettings");
                if (levels != null)
                {
                    for (int i = 0; i < levels.arraySize; i++)
                    {
                        SerializedProperty level = levels.GetArrayElementAtIndex(i);
                        SerializedProperty custom = level.FindPropertyRelative("customRenderPipeline");
                        if (custom == null)
                        {
                            continue;
                        }

                        if (custom.objectReferenceValue != pipeline)
                        {
                            custom.objectReferenceValue = pipeline;
                            changed = true;
                        }
                    }

                    if (changed)
                    {
                        so.ApplyModifiedPropertiesWithoutUndo();
                    }
                }
            }

            AssetDatabase.SaveAssets();

            if (changed)
            {
                Debug.Log("[Puppeteers] URP 2D включён: " + pipeline.name);
            }
        }

        static void EnsureLinearColorSpace()
        {
            if (PlayerSettings.colorSpace != ColorSpace.Linear)
            {
                PlayerSettings.colorSpace = ColorSpace.Linear;
                Debug.Log("[Puppeteers] Color space переключён на Linear (нужно для 2D-света URP).");
            }
        }

        static void EnsureNewInputSystem()
        {
            Object[] projectSettings = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset");
            if (projectSettings == null || projectSettings.Length == 0)
            {
                return;
            }

            var so = new SerializedObject(projectSettings[0]);
            SerializedProperty prop = so.FindProperty("activeInputHandler");
            if (prop == null)
            {
                return;
            }

            // 0 = старый Input Manager, 1 = Input System, 2 = оба.
            if (prop.intValue != 1)
            {
                prop.intValue = 1;
                so.ApplyModifiedPropertiesWithoutUndo();
                Debug.Log("[Puppeteers] Active Input Handling: Input System Package (New).");
            }
        }
    }
}
