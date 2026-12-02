// Minimal UnityEngine/UnityEditor stubs so the Editor bridge compiles and runs
// under plain dotnet (staging-only; never copied into the Unity project).
using System;

namespace UnityEngine
{
    public static class Debug
    {
        public static void Log(object message) { Console.WriteLine("[log] " + message); }
        public static void LogWarning(object message) { Console.WriteLine("[warn] " + message); }
        public static void LogError(object message) { Console.WriteLine("[error] " + message); }
    }
}

namespace UnityEditor
{
    [AttributeUsage(AttributeTargets.Method)]
    public sealed class MenuItemAttribute : Attribute
    {
        public MenuItemAttribute(string path) { }
    }

    public static class AssetDatabase
    {
        public static void Refresh() { }
    }
}
