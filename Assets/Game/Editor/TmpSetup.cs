using System.IO;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Подготовка TextMeshPro: Essential Resources (кладётся в Assets/TextMesh Pro
    /// скриптом Tools/extract_unitypackage.py) и SDF-шрифт с кириллицей для интерфейса.
    /// Исходник — LiberationSans.ttf из TMP Essentials (лицензия OFL, можно распространять).
    /// </summary>
    public static class TmpSetup
    {
        const string SettingsPath = "Assets/TextMesh Pro/Resources/TMP Settings.asset";
        const string SourceFontPath = "Assets/TextMesh Pro/Fonts/LiberationSans.ttf";
        const string FontFolder = "Assets/Game/UI/Fonts";
        const string FontPath = FontFolder + "/UiFontSDF.asset";

        // ASCII + русский алфавит + типографские знаки: запекаем в атлас,
        // чтобы интерфейс не зависел от системных шрифтов и работал в билде.
        const string BakeChars =
            " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`" +
            "abcdefghijklmnopqrstuvwxyz{|}~" +
            "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ" +
            "абвгдеёжзийклмнопрстуфхцчшщъыьэюя" +
            "«»—–…№";

        public static void EnsureAll()
        {
            EnsureEssentials();
            EnsureFont();
        }

        static void EnsureEssentials()
        {
            if (File.Exists(SettingsPath))
            {
                return;
            }

            // Запасной путь для машин без заранее извлечённых ресурсов.
            TMP_PackageResourceImporter.ImportResources(true, false, false);
            AssetDatabase.Refresh();
            Debug.Log("[Puppeteers] TMP Essential Resources requested through Package importer.");
        }

        static void EnsureFont()
        {
            TMP_FontAsset existing = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            if (existing != null)
            {
                EnsureDefaultFont(existing);
                return;
            }

            Font sourceFont = AssetDatabase.LoadAssetAtPath<Font>(SourceFontPath);
            if (sourceFont == null)
            {
                Debug.LogWarning("[Puppeteers] TMP: исходный шрифт не найден: " + SourceFontPath +
                                 " — запустите Tools/extract_unitypackage.py для TMP Essentials.");
                return;
            }

            TMP_FontAsset fontAsset = TMP_FontAsset.CreateFontAsset(
                sourceFont,
                90,
                9,
                GlyphRenderMode.SDFAA,
                1024,
                1024,
                AtlasPopulationMode.Dynamic,
                true);

            if (fontAsset == null)
            {
                Debug.LogWarning("[Puppeteers] TMP: не удалось создать SDF-шрифт из " + SourceFontPath);
                return;
            }

            string missing;
            bool baked = fontAsset.TryAddCharacters(BakeChars, out missing);
            fontAsset.name = "UiFontSDF";

            Directory.CreateDirectory(FontFolder);
            AssetDatabase.CreateAsset(fontAsset, FontPath);

            Texture2D[] atlas = fontAsset.atlasTextures;
            for (int i = 0; i < atlas.Length; i++)
            {
                if (atlas[i] != null)
                {
                    atlas[i].name = "UiFontSDF Atlas " + i;
                    AssetDatabase.AddObjectToAsset(atlas[i], fontAsset);
                }
            }

            if (fontAsset.material != null)
            {
                fontAsset.material.name = "UiFontSDF Material";
                AssetDatabase.AddObjectToAsset(fontAsset.material, fontAsset);
            }

            EditorUtility.SetDirty(fontAsset);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            Debug.Log("[Puppeteers] TMP font created from LiberationSans | baked=" + baked +
                      " | mode=" + fontAsset.atlasPopulationMode +
                      " | missing=" + (string.IsNullOrEmpty(missing) ? "none" : missing));

            EnsureDefaultFont(fontAsset);
        }

        static void EnsureDefaultFont(TMP_FontAsset font)
        {
            TMP_Settings settings = AssetDatabase.LoadAssetAtPath<TMP_Settings>(SettingsPath);
            if (settings == null)
            {
                return;
            }

            if (TMP_Settings.defaultFontAsset != font)
            {
                TMP_Settings.defaultFontAsset = font;
                EditorUtility.SetDirty(settings);
                AssetDatabase.SaveAssets();
                Debug.Log("[Puppeteers] TMP default font set to UiFontSDF.");
            }
        }
    }
}
