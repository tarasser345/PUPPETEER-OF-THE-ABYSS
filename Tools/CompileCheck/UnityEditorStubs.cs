// Р—Р°РіР»СѓС€РєРё UnityEditor вЂ” С‚РѕР»СЊРєРѕ РґР»СЏ РєРѕРјРїРёР»СЏС†РёРѕРЅРЅРѕР№ РїСЂРѕРІРµСЂРєРё РІРЅРµ Unity.
using System;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace UnityEditor
{
    public static class AssetDatabase
    {
        public static UnityEngine.Object[] LoadAllAssetsAtPath(string path) => new UnityEngine.Object[0];
        public static void SaveAssets() { }
        public static void Refresh() { }
    }

    public class SerializedProperty
    {
        public int arraySize;
        public string stringValue;
        public int intValue;
        public bool boolValue;
        public SerializedProperty GetArrayElementAtIndex(int i) => this;
    }

    public class SerializedObject
    {
        public SerializedObject(UnityEngine.Object o) { }
        public SerializedProperty FindProperty(string path) => new SerializedProperty();
        public bool ApplyModifiedProperties() => true;
        public void Update() { }
    }

    public static class EditorApplication
    {
        public delegate void CallbackFunction();
        public static CallbackFunction delayCall;
        public static CallbackFunction update;
        public static bool isPlayingOrWillChangePlaymode => false;
        public static bool isCompiling => false;
        public static bool isUpdating => false;
        public static bool isPlaying => false;
        public static double timeSinceStartup => 0;
        public static void EnterPlaymode() { }
        public static void ExitPlaymode() { }
        public static void Exit(int code) { }
    }

    public static class SessionState
    {
        public static bool GetBool(string key, bool def) => def;
        public static void SetBool(string key, bool value) { }
        public static int GetInt(string key, int def) => def;
        public static void SetInt(string key, int value) { }
    }

    public class MenuItem : Attribute
    {
        public MenuItem(string path) { }
        public MenuItem(string path, bool isValidateFunction) { }
        public MenuItem(string path, bool isValidateFunction, int priority) { }
    }

    public class InitializeOnLoadAttribute : Attribute { }
    public class InitializeOnLoadMethodAttribute : Attribute { }

    public class EditorBuildSettingsScene
    {
        public EditorBuildSettingsScene(string path, bool enabled) { }
    }

    public static class EditorBuildSettings
    {
        public static EditorBuildSettingsScene[] scenes { get; set; }
    }

    public static class PlayerSettings
    {
        public static string productName { get; set; }
        public static string companyName { get; set; }
        public static int defaultScreenWidth { get; set; }
        public static int defaultScreenHeight { get; set; }
        public static FullScreenMode fullScreenMode { get; set; }
        public static bool runInBackground { get; set; }
        public static bool resizableWindow { get; set; }
        public static bool visibleInBackground { get; set; }
        public static ColorSpace colorSpace { get; set; }
    }

    public enum EditorBehaviorMode { Mode3D, Mode2D }

    public static class EditorSettings
    {
        public static EditorBehaviorMode defaultBehaviorMode { get; set; }
    }

    public enum TextureImporterType { Default, NormalMap, Sprite, Cursor, Cookie }
    public enum SpriteImportMode { None, Single, Multiple, Polygon }
    public enum TextureImporterCompression { Uncompressed, Compressed, CompressedHQ, CompressedLQ }

    public class AssetImporter : UnityEngine.Object
    {
        public string assetPath;
    }

    public class TextureImporter : AssetImporter
    {
        public TextureImporterType textureType { get; set; }
        public SpriteImportMode spriteImportMode { get; set; }
        public float spritePixelsPerUnit { get; set; }
        public FilterMode filterMode { get; set; }
        public bool mipmapEnabled { get; set; }
        public bool alphaIsTransparency { get; set; }
        public TextureImporterCompression textureCompression { get; set; }
        public int maxTextureSize { get; set; }
        public TextureWrapMode wrapMode { get; set; }
    }

    public class AssetPostprocessor
    {
        public string assetPath;
        public AssetImporter assetImporter;
    }

}

namespace UnityEditor.SceneManagement
{
    public enum NewSceneSetup { EmptyScene, DefaultGameObjects }
    public enum NewSceneMode { Single, Additive }

    public static class EditorSceneManager
    {
        public static UnityEngine.SceneManagement.Scene NewScene(NewSceneSetup setup, NewSceneMode mode) => new UnityEngine.SceneManagement.Scene();
        public static bool SaveScene(UnityEngine.SceneManagement.Scene scene, string path) => true;
        public static UnityEngine.SceneManagement.Scene OpenScene(string path) => new UnityEngine.SceneManagement.Scene();
    }
}

namespace UnityEditor.PackageManager
{
    public static class Client
    {
        public static object Add(string identifier) => null;
    }
}
