using System;
using System.IO;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Сохранение прогресса (ТЗ: JSON в persistentDataPath).</summary>
    [Serializable]
    public class SaveData
    {
        public int version = 2;
        public string levelId = "tutorial";
        public bool hasCheckpoint;
        public string checkpointLevel = "tutorial";
        public float checkpointX;
        public float checkpointY;
        public int souls;
        public int maxHearts = 5;
        public int deaths;
        public bool bossDefeated;
        public bool curtainCut;
        public bool richterDefeated;
        public bool relicMonocle;
        public bool bonnieDefeated;
        public bool relicTicket;
        public bool ticketUsed;
        public bool trialCleared;
        public int bows;
        public bool box13Found;
        public bool operaSecretFound;
        public bool circusSecretFound;
        public string[] cutCurtains = new string[0];
        public bool puppeteerRevealed;
        public bool act2Started;
        public bool puppeteerDefeated;
        public string lastGreeting = "";
        public string[] seenTalks = new string[0];
        public bool shadowDefeated;
        public int[] upgrades = new int[0];

        // --- Акт III и финал (аддитивно; старые сейвы читаются с false) ---
        public bool act3Started;
        public bool blackDefeated;
        public bool relicGlasses;
        public bool directorDefeated;
        public bool finaleSeen;
        public bool trueEnding;
        public bool bookRead;
    }

    /// <summary>
    /// Простое сохранение забега: костёр/точка возрождения, души, сердца, смерти, флаг босса.
    /// Пишется при отдыхе у софита и при завершении акта; загружается при старте игры.
    /// </summary>
    public static class SaveManager
    {
        const string FileName = "save.json";

        public static string SavePath
        {
            get { return Path.Combine(Application.persistentDataPath, FileName); }
        }

        public static SaveData Capture()
        {
            var cutCurtains = new string[GameSession.CutCurtains.Count];
            GameSession.CutCurtains.CopyTo(cutCurtains);
            var seenTalks = new string[GameSession.SeenTalks.Count];
            GameSession.SeenTalks.CopyTo(seenTalks);
            var data = new SaveData
            {
                levelId = GameSession.CurrentLevel,
                hasCheckpoint = GameSession.HasCheckpoint,
                checkpointLevel = GameSession.RespawnLevel,
                checkpointX = GameSession.RespawnPos.x,
                checkpointY = GameSession.RespawnPos.y,
                souls = GameSession.Souls,
                maxHearts = GameSession.MaxHearts,
                deaths = GameSession.Deaths,
                bossDefeated = GameSession.BossDefeated,
                curtainCut = GameSession.CurtainCut,
                richterDefeated = GameSession.RichterDefeated,
                relicMonocle = GameSession.RelicMonocle,
                bonnieDefeated = GameSession.BonnieDefeated,
                relicTicket = GameSession.RelicTicket,
                ticketUsed = GameSession.TicketUsed,
                trialCleared = GameSession.TrialCleared,
                bows = GameSession.Bows,
                box13Found = GameSession.Box13Found,
                operaSecretFound = GameSession.OperaSecretFound,
                circusSecretFound = GameSession.CircusSecretFound,
                cutCurtains = cutCurtains,
                puppeteerRevealed = GameSession.PuppeteerRevealed,
                act2Started = GameSession.Act2Started,
                puppeteerDefeated = GameSession.PuppeteerDefeated,
                lastGreeting = GameSession.LastGreeting,
                seenTalks = seenTalks,
                shadowDefeated = GameSession.ShadowDefeated,
                upgrades = Progression.Export(),
                act3Started = GameSession.Act3Started,
                blackDefeated = GameSession.BlackDefeated,
                relicGlasses = GameSession.RelicGlasses,
                directorDefeated = GameSession.DirectorDefeated,
                finaleSeen = GameSession.FinaleSeen,
                trueEnding = GameSession.TrueEnding,
                bookRead = GameSession.BookRead
            };
            return data;
        }

        public static void Apply(SaveData data)
        {
            if (data == null)
            {
                return;
            }

            GameSession.CurrentLevel = data.levelId;
            GameSession.HasCheckpoint = data.hasCheckpoint;
            GameSession.RespawnLevel = data.checkpointLevel;
            GameSession.RespawnPos = new Vector2(data.checkpointX, data.checkpointY);
            GameSession.Souls = data.souls;
            GameSession.MaxHearts = Mathf.Max(1, data.maxHearts);
            GameSession.Pips = Mathf.Min(GameSession.Pips, GameSession.MaxPips);
            GameSession.Deaths = data.deaths;
            GameSession.BossDefeated = data.bossDefeated;
            GameSession.CurtainCut = data.curtainCut;
            GameSession.RichterDefeated = data.richterDefeated;
            GameSession.RelicMonocle = data.relicMonocle;
            GameSession.BonnieDefeated = data.bonnieDefeated;
            GameSession.RelicTicket = data.relicTicket;
            GameSession.TicketUsed = data.ticketUsed;
            GameSession.TrialCleared = data.trialCleared;
            GameSession.Bows = data.bows;
            GameSession.Box13Found = data.box13Found;
            GameSession.OperaSecretFound = data.operaSecretFound;
            GameSession.CircusSecretFound = data.circusSecretFound;
            GameSession.CutCurtains.Clear();
            if (data.cutCurtains != null)
            {
                for (int i = 0; i < data.cutCurtains.Length; i++)
                {
                    if (!string.IsNullOrEmpty(data.cutCurtains[i]))
                    {
                        GameSession.CutCurtains.Add(data.cutCurtains[i]);
                    }
                }
            }

            GameSession.ShadowDefeated = data.shadowDefeated;
            GameSession.PuppeteerRevealed = data.puppeteerRevealed;
            GameSession.Act2Started = data.act2Started;
            GameSession.PuppeteerDefeated = data.puppeteerDefeated;
            // Акт III: поля аддитивные, у старых сейвов они просто false.
            GameSession.Act3Started = data.act3Started;
            GameSession.BlackDefeated = data.blackDefeated;
            GameSession.RelicGlasses = data.relicGlasses;
            GameSession.DirectorDefeated = data.directorDefeated;
            GameSession.FinaleSeen = data.finaleSeen;
            GameSession.TrueEnding = data.trueEnding;
            GameSession.BookRead = data.bookRead;
            GameSession.LastGreeting = data.lastGreeting ?? "";
            GameSession.SeenTalks.Clear();
            if (data.seenTalks != null)
            {
                for (int i = 0; i < data.seenTalks.Length; i++)
                {
                    if (!string.IsNullOrEmpty(data.seenTalks[i]))
                    {
                        GameSession.SeenTalks.Add(data.seenTalks[i]);
                    }
                }
            }
            Progression.Import(data.upgrades);
        }

        public static void Save()
        {
            try
            {
                SaveTo(SavePath, Capture());
            }
            catch (Exception e)
            {
                Debug.LogWarning("[Puppeteers] Не удалось сохранить прогресс: " + e.Message);
            }
        }

        public static SaveData Load()
        {
            try
            {
                return LoadFrom(SavePath);
            }
            catch (Exception e)
            {
                Debug.LogWarning("[Puppeteers] Не удалось загрузить сохранение: " + e.Message);
                return null;
            }
        }

        public static bool SaveTo(string path, SaveData data)
        {
            if (string.IsNullOrEmpty(path) || data == null)
            {
                return false;
            }

            string directory = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(directory) && !Directory.Exists(directory))
            {
                Directory.CreateDirectory(directory);
            }

            File.WriteAllText(path, JsonUtility.ToJson(data, true));
            return true;
        }

        public static SaveData LoadFrom(string path)
        {
            if (string.IsNullOrEmpty(path) || !File.Exists(path))
            {
                return null;
            }

            string json = File.ReadAllText(path);
            if (string.IsNullOrEmpty(json))
            {
                return null;
            }

            SaveData data = JsonUtility.FromJson<SaveData>(json);
            if (data == null || data.version <= 0)
            {
                return null;
            }

            return data;
        }

        public static void Clear()
        {
            try
            {
                if (File.Exists(SavePath))
                {
                    File.Delete(SavePath);
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning("[Puppeteers] Не удалось удалить сохранение: " + e.Message);
            }
        }

        /// <summary>Проверка сериализации без записи в боевой слот (для автотестов).</summary>
        public static bool SelfTest()
        {
            string path = Path.Combine(Path.GetTempPath(), "potb_save_selftest.json");
            try
            {
                var sample = new SaveData
                {
                    levelId = "foyer",
                    hasCheckpoint = true,
                    checkpointLevel = "foyer",
                    checkpointX = 12.5f,
                    checkpointY = 4.25f,
                    souls = 42,
                    maxHearts = 6,
                    deaths = 3,
                    bossDefeated = true,
                    act3Started = true,
                    blackDefeated = true,
                    relicGlasses = true,
                    directorDefeated = true,
                    finaleSeen = true,
                    trueEnding = true,
                    bookRead = true,
                    upgrades = new[] { 1, 0, 2, 0, 0, 1 }
                };

                if (!SaveTo(path, sample))
                {
                    return false;
                }

                SaveData loaded = LoadFrom(path);
                if (loaded == null)
                {
                    return false;
                }

                return loaded.levelId == sample.levelId
                       && loaded.hasCheckpoint == sample.hasCheckpoint
                       && loaded.souls == sample.souls
                       && loaded.maxHearts == sample.maxHearts
                       && loaded.deaths == sample.deaths
                       && loaded.bossDefeated == sample.bossDefeated
                       && loaded.act3Started == sample.act3Started
                       && loaded.blackDefeated == sample.blackDefeated
                       && loaded.relicGlasses == sample.relicGlasses
                       && loaded.directorDefeated == sample.directorDefeated
                       && loaded.finaleSeen == sample.finaleSeen
                       && loaded.trueEnding == sample.trueEnding
                       && loaded.bookRead == sample.bookRead
                       && loaded.upgrades != null
                       && loaded.upgrades.Length == sample.upgrades.Length
                       && loaded.upgrades[2] == sample.upgrades[2]
                       && Mathf.Abs(loaded.checkpointX - sample.checkpointX) < 0.001f;
            }
            finally
            {
                try
                {
                    if (File.Exists(path))
                    {
                        File.Delete(path);
                    }
                }
                catch (Exception)
                {
                    // Тестовый файл во временной папке — не критично.
                }
            }
        }
    }
}
