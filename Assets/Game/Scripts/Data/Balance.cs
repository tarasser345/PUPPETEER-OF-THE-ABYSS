using UnityEngine;

namespace Puppeteers
{
    /// <summary>Доступ к таблице баланса из кода. Ассет лежит в Resources/Data/GameBalance.</summary>
    public static class Balance
    {
        const string ResourcePath = "Data/GameBalance";

        static GameBalance current;

        public static GameBalance Current
        {
            get
            {
                if (current != null)
                {
                    return current;
                }

                current = Resources.Load<GameBalance>(ResourcePath);
                if (current == null)
                {
                    current = ScriptableObject.CreateInstance<GameBalance>();
                    current.EnsureDefaults();
                    Debug.LogWarning("[Puppeteers] GameBalance не найден в Resources/" + ResourcePath +
                                     " — используются значения по умолчанию из кода.");
                    return current;
                }

                current.EnsureDefaults();
                return current;
            }
        }

        public static PlayerBalance Player
        {
            get { return Current.player; }
        }

        /// <summary>Сбросить кэш (например, после правки ассета в редакторе).</summary>
        public static void Reload()
        {
            current = null;
        }
    }
}
