using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Простая локализация RU/EN без пакетов. Тексты лежат в LocalizationTable.cs,
    /// переключение — F1 или из меню паузы, выбор запоминается в PlayerPrefs.
    /// </summary>
    public static class L
    {
        const string PrefsKey = "potb.lang";
        static bool initialized;

        public static bool Ru { get; private set; }

        public static void Init()
        {
            if (initialized)
            {
                return;
            }

            initialized = true;
            int pref = PlayerPrefs.GetInt(PrefsKey, -1);
            if (pref >= 0)
            {
                Ru = pref == 1;
            }
            else
            {
                Ru = Application.systemLanguage == SystemLanguage.Russian
                     || Application.systemLanguage == SystemLanguage.Belarusian
                     || Application.systemLanguage == SystemLanguage.Ukrainian;
            }
        }

        public static void SetLanguage(bool ru)
        {
            // Инициализируемся до установки, иначе Init() перезапишет выбор системным языком.
            Init();
            Ru = ru;
            PlayerPrefs.SetInt(PrefsKey, ru ? 1 : 0);
            PlayerPrefs.Save();
        }

        public static void Toggle()
        {
            SetLanguage(!Ru);
        }

        public static string T(string key)
        {
            Init();
            Dictionary<string, string> table = Ru ? LocalizationTable.Ru : LocalizationTable.En;
            string value;
            if (table.TryGetValue(key, out value))
            {
                return value;
            }

            if (LocalizationTable.En.TryGetValue(key, out value))
            {
                return value;
            }

            return "[" + key + "]";
        }

        public static string T(string key, params object[] args)
        {
            string template = T(key);
            try
            {
                return string.Format(CultureInfo.InvariantCulture, template, args);
            }
            catch (System.FormatException)
            {
                return template;
            }
        }
    }
}
