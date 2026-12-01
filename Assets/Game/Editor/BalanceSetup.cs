using System.IO;
using UnityEditor;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Создание и поддержка ScriptableObject-таблицы баланса.
    /// Сам ассет лежит в Resources, чтобы грузиться без ссылок из сцены.
    /// </summary>
    public static class BalanceSetup
    {
        public const string AssetFolder = "Assets/Game/Resources/Data";
        public const string AssetPath = AssetFolder + "/GameBalance.asset";

        public static void EnsureAsset()
        {
            // Скрипт GameBalance должен быть импортирован, иначе Unity не свяжет ассет с типом.
            MonoScript script = AssetDatabase.LoadAssetAtPath<MonoScript>("Assets/Game/Scripts/Data/GameBalance.cs");
            if (script == null || script.GetClass() == null)
            {
                Debug.LogWarning("[Puppeteers] GameBalance.cs ещё не импортирован — ассет баланса создадим при следующем запуске.");
                return;
            }

            GameBalance existing = AssetDatabase.LoadAssetAtPath<GameBalance>(AssetPath);
            if (existing != null)
            {
                existing.EnsureDefaults();
                EditorUtility.SetDirty(existing);
                AssetDatabase.SaveAssets();
                return;
            }

            if (!Directory.Exists(AssetFolder))
            {
                Directory.CreateDirectory(AssetFolder);
                AssetDatabase.Refresh();
            }

            var balance = ScriptableObject.CreateInstance<GameBalance>();
            balance.EnsureDefaults();
            AssetDatabase.CreateAsset(balance, AssetPath);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Puppeteers] GameBalance asset created: " + AssetPath);
        }
    }
}
