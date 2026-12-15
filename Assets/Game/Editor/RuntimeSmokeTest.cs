using System.Collections.Generic;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Дымовой тест рантайма: входит в Play mode в batchmode, ждёт сборку мира,
    /// проверяет игрока/уровень/сердца и наносит тестовый урон. Запускается только
    /// по флагу из командной строки (Tools/verify_play.ps1), в обычной сессии не мешает.
    /// </summary>
    [InitializeOnLoad]
    public static class RuntimeSmokeTest
    {
        const string PendingKey = "potb.smoke.pending";
        const string Marker = "[PUPPETEERS-SMOKE]";

        static readonly List<string> errors = new List<string>();
        static double startedAt;
        static int phase;
        static double phaseStarted;
        static string foyerReport = "";
        static bool finished;
        static string tutorialReport = "";
        static bool subscribed;

        static RuntimeSmokeTest()
        {
            if (!SessionState.GetBool(PendingKey, false))
            {
                return;
            }

            if (!Application.isBatchMode)
            {
                // Флаг мог остаться от прерванного прогона — в GUI не вмешиваемся.
                SessionState.SetBool(PendingKey, false);
                return;
            }

            Subscribe();
        }

        static void Subscribe()
        {
            if (subscribed)
            {
                return;
            }

            subscribed = true;
            startedAt = EditorApplication.timeSinceStartup;
            Application.logMessageReceived += OnLog;
            EditorApplication.update += Tick;
            Debug.Log(Marker + " start (waiting for play mode)");
        }

        /// <summary>Точка входа для -executeMethod.</summary>
        public static void RunFromCommandLine()
        {
            SessionState.SetBool(PendingKey, true);

            // Тесты не должны зависеть от сохранения, оставленного игроком.
            SaveManager.Clear();

            const string tutorialScene = "Assets/Game/Scenes/01_Tutorial.unity";
            if (System.IO.File.Exists(tutorialScene))
            {
                Debug.Log(Marker + " opening " + tutorialScene);
                EditorSceneManager.OpenScene(tutorialScene);
            }
            else
            {
                // Запасной путь: собрать сцену на месте.
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var go = new GameObject("GameBootstrap");
                go.AddComponent<GameBootstrap>();
                Debug.Log(Marker + " tutorial scene missing, using generated one");
            }

            Debug.Log(Marker + " entering play mode");
            EditorApplication.EnterPlaymode();
        }

        static void OnLog(string condition, string stackTrace, LogType type)
        {
            if (type != LogType.Exception && type != LogType.Error)
            {
                return;
            }

            if (condition != null && condition.StartsWith(Marker))
            {
                return;
            }

            bool fromOurCode = stackTrace != null
                               && (stackTrace.Contains("Assembly-CSharp") || stackTrace.Contains("Puppeteers"));

            // Исключения самого редактора (например, поисковый индекс в batchmode) — не наша проблема.
            if (type == LogType.Exception && !fromOurCode)
            {
                return;
            }

            string firstFrame = "";
            if (!string.IsNullOrEmpty(stackTrace))
            {
                int nl = stackTrace.IndexOf('\n');
                firstFrame = nl > 0 ? stackTrace.Substring(0, nl).Trim() : stackTrace.Trim();
            }

            errors.Add(type + ": " + condition + " | " + firstFrame);
        }

        static void Tick()
        {
            double now = EditorApplication.timeSinceStartup;
            double elapsed = now - startedAt;

            if (!EditorApplication.isPlaying)
            {
                if (elapsed > 60.0)
                {
                    Fail("play mode did not start in 60s");
                }

                return;
            }

            if (finished)
            {
                return;
            }

            try
            {
                if (phase == 0 && elapsed >= 3.5)
                {
                    if (!ValidateTutorial(elapsed))
                    {
                        return;
                    }

                    phase = 1;
                    phaseStarted = now;
                    Debug.Log(Marker + " tutorial ok, going to arena");
                    GameBootstrap.GoToLevel("arena");
                    return;
                }

                if (phase == 1 && now - phaseStarted >= 3.0)
                {
                    ValidateArena(now - startedAt);
                    return;
                }

                if (phase == 2 && now - phaseStarted >= 3.0)
                {
                    ValidateFoyer(now - startedAt);
                    return;
                }

                if (phase == 3 && now - phaseStarted >= 1.0)
                {
                    if (!CutsceneDirector.IsPlaying)
                    {
                        Fail("boss intro cutscene did not start");
                        return;
                    }

                    phase = 4;
                    phaseStarted = now;
                    Debug.Log(Marker + " boss intro cutscene started");
                    return;
                }

                if (phase == 4 && now - phaseStarted >= 7.5)
                {
                    if (CutsceneDirector.IsPlaying)
                    {
                        Fail("boss intro cutscene stuck");
                        return;
                    }

                    Camera cam = Game.Camera != null ? Game.Camera.Camera : null;
                    if (cam == null || Mathf.Abs(cam.orthographicSize - 7.4f) > 0.6f)
                    {
                        Fail("camera did not return after cutscene: " +
                             (cam != null ? cam.orthographicSize.ToString("0.00") : "no camera"));
                        return;
                    }

                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || !boss.IsAlive)
                    {
                        Fail("boss is not alive after intro");
                        return;
                    }

                    // «Антракт»: на половине HP босс объявляет паузу и становится уязвим.
                    boss.TryTakeHit(HitInfo.Make(30, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 45;
                    phaseStarted = now;
                    return;
                }

                if (phase == 45 && now - phaseStarted >= 0.6)
                {
                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || !boss.InIntermission)
                    {
                        Fail("boss intermission was not triggered at half HP");
                        return;
                    }

                    phase = 46;
                    phaseStarted = now;
                    return;
                }

                if (phase == 46 && now - phaseStarted >= 3.0)
                {
                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || boss.InIntermission)
                    {
                        Fail("boss intermission did not end");
                        return;
                    }

                    Debug.Log(Marker + " boss intermission ok, killing boss to check victory flow");
                    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 5;
                    phaseStarted = now;
                    return;
                }

                if (phase == 5 && now - phaseStarted >= 1.0)
                {
                    if (!CutsceneDirector.IsPlaying)
                    {
                        Fail("victory cutscene did not start after boss death");
                        return;
                    }

                    phase = 6;
                    phaseStarted = now;
                    Debug.Log(Marker + " victory cutscene started");
                    return;
                }

                if (phase == 6 && now - phaseStarted >= 9.0)
                {
                    if (CutsceneDirector.IsPlaying)
                    {
                        Fail("victory cutscene stuck");
                        return;
                    }

                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "foyer")
                    {
                        Fail("hub did not load after victory: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    if (!GameSession.BossDefeated)
                    {
                        Fail("boss defeated flag not set");
                        return;
                    }

                    TraderKris trader = TraderKris.Current;
                    if (trader == null)
                    {
                        Fail("Christian NPC missing at the desk");
                        return;
                    }

                    if (ctx.Player == null)
                    {
                        Fail("player missing in hub");
                        return;
                    }

                    GameSession.AddSouls(100);
                    trader.Interact(ctx.Player);
                    if (!KrisMenu.IsOpen)
                    {
                        Fail("Kris dialogue menu did not open");
                        return;
                    }

                    if (KrisMenu.Instance.GreetingKeyForTest != "kris.greet.after_usher")
                    {
                        Fail("Kris greeting is not contextual: " + KrisMenu.Instance.GreetingKeyForTest);
                        return;
                    }

                    KrisMenu.Instance.Choose(0);
                    if (!KrisMenu.Instance.InTopicMenu)
                    {
                        Fail("Kris topic submenu did not open");
                        return;
                    }

                    KrisMenu.Instance.Choose(0);
                    if (!KrisMenu.Instance.InDialogue)
                    {
                        Fail("Kris dialogue topic did not open");
                        return;
                    }

                    KrisMenu.Instance.Back();
                    if (KrisMenu.Instance.InDialogue || !KrisMenu.Instance.InTopicMenu)
                    {
                        Fail("Kris dialogue topic did not close back to the topic menu");
                        return;
                    }

                    KrisMenu.Instance.Back();
                    if (KrisMenu.Instance.InTopicMenu)
                    {
                        Fail("Kris topic submenu did not close back to the main menu");
                        return;
                    }

                    // «Книга зала» открывается из меню и показывает записи администратора.
                    KrisMenu.Instance.OpenBookForTest();
                    if (!LorePanel.IsOpen)
                    {
                        Fail("Kris book did not open the lore panel");
                        return;
                    }

                    LorePanel.Instance.Close();
                    Debug.Log(Marker + " book of the hall ok");

                    if (GameSession.Souls < Progression.Cost(0))
                    {
                        Fail("not enough souls to test the shop");
                        return;
                    }

                    KrisMenu.Instance.OpenShopForTest();
                    if (!ShopUI.IsOpen)
                    {
                        Fail("shop did not open from Kris menu");
                        return;
                    }

                    int before = Progression.Level(0);
                    bool bought = ShopUI.Instance != null && ShopUI.Instance.TryBuy(0);
                    if (!bought || Progression.Level(0) != before + 1)
                    {
                        Fail("shop upgrade purchase failed");
                        return;
                    }

                    ShopUI.Instance.Close();

                    if (!ValidateDecorations(ctx))
                    {
                        return;
                    }

                    phase = 7;
                    phaseStarted = now;
                    Debug.Log(Marker + " hub + trader + shop ok");
                    return;
                }

                if (phase == 7 && now - phaseStarted >= 1.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Player == null)
                    {
                        Fail("player missing for movement test");
                        return;
                    }

                    if (!ValidatePauseMenu(ctx))
                    {
                        return;
                    }

                    if (!ValidateMovementKit(ctx.Player))
                    {
                        return;
                    }

                    if (!ValidateAirJump(ctx.Player))
                    {
                        return;
                    }

                    if (!ValidateOvation(ctx.Player))
                    {
                        return;
                    }

                    if (!ValidateRangedAttack(ctx.Player))
                    {
                        return;
                    }

                    if (!ValidateTicketSave(ctx.Player))
                    {
                        return;
                    }

                    if (!ValidateInteractables(ctx))
                    {
                        return;
                    }

                    Debug.Log(Marker + " hub checks done, entering opera");
                    GameBootstrap.GoToLevel("opera");
                    phase = 8;
                    phaseStarted = now;
                    return;
                }

                if (phase == 8 && now - phaseStarted >= 5.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "opera")
                    {
                        Fail("opera level did not load: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || !boss.IsAlive || boss.BossId != "boss.richter")
                    {
                        Fail("Richter is not present: " + (boss != null ? boss.BossId : "none"));
                        return;
                    }

                    if (!LevelHasKind(ctx, EnemyKind.Violinist) || !LevelHasKind(ctx, EnemyKind.Conductor))
                    {
                        Fail("opera does not use its unique bestiary (violinist/conductor)");
                        return;
                    }

                    Debug.Log(Marker + " opera loaded, killing Richter");
                    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 9;
                    phaseStarted = now;
                    return;
                }

                if (phase == 9 && now - phaseStarted >= 1.0)
                {
                    if (!CutsceneDirector.IsPlaying)
                    {
                        Fail("Richter victory cutscene did not start");
                        return;
                    }

                    phase = 10;
                    phaseStarted = now;
                    return;
                }

                if (phase == 10 && now - phaseStarted >= 10.0)
                {
                    if (CutsceneDirector.IsPlaying)
                    {
                        Fail("Richter victory cutscene stuck");
                        return;
                    }

                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "foyer")
                    {
                        Fail("hub did not load after Richter: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    if (!GameSession.RichterDefeated || !GameSession.RelicMonocle)
                    {
                        Fail("relic flags not set after Richter");
                        return;
                    }

                    Debug.Log(Marker + " opera + Richter + relic ok, entering circus");
                    GameBootstrap.GoToLevel("circus");
                    phase = 11;
                    phaseStarted = now;
                    return;
                }

                if (phase == 11 && now - phaseStarted >= 5.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "circus")
                    {
                        Fail("circus level did not load: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || !boss.IsAlive || boss.BossId != "boss.bonnie")
                    {
                        Fail("Bonnie is not present: " + (boss != null ? boss.BossId : "none"));
                        return;
                    }

                    if (!LevelHasKind(ctx, EnemyKind.Juggler) || !LevelHasKind(ctx, EnemyKind.Strongman))
                    {
                        Fail("circus does not use its unique bestiary (juggler/strongman)");
                        return;
                    }

                    Debug.Log(Marker + " circus loaded, killing Bonnie");
                    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 12;
                    phaseStarted = now;
                    return;
                }

                if (phase == 12 && now - phaseStarted >= 1.0)
                {
                    if (!CutsceneDirector.IsPlaying)
                    {
                        Fail("Bonnie victory cutscene did not start");
                        return;
                    }

                    phase = 13;
                    phaseStarted = now;
                    return;
                }

                if (phase == 13 && now - phaseStarted >= 10.0)
                {
                    if (CutsceneDirector.IsPlaying)
                    {
                        Fail("Bonnie victory cutscene stuck");
                        return;
                    }

                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "foyer")
                    {
                        Fail("hub did not load after Bonnie: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    if (!GameSession.BonnieDefeated || !GameSession.RelicTicket)
                    {
                        Fail("ticket relic flags not set after Bonnie");
                        return;
                    }

                    if (!FinalDoorUnlocked(ctx))
                    {
                        Fail("final door is not unlocked in the hub");
                        return;
                    }

                    Debug.Log(Marker + " final door unlocked, entering trial room");
                    GameBootstrap.GoToLevel("trial");
                    phase = 14;
                    phaseStarted = now;
                    return;
                }

                if (phase == 14 && now - phaseStarted >= 5.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "trial")
                    {
                        Fail("trial level did not load: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    if (FindFirst<TrialArena>() == null)
                    {
                        Fail("trial arena missing on the trial level");
                        return;
                    }

                    KillAllEnemies(ctx);
                    phase = 15;
                    phaseStarted = now;
                    return;
                }

                if (phase == 15 && now - phaseStarted >= 1.8)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null)
                    {
                        Fail("level missing during trial");
                        return;
                    }

                    if (ctx.Level.Def.Id == "trial")
                    {
                        KillAllEnemies(ctx);
                        phaseStarted = now;
                        return;
                    }

                    if (!GameSession.TrialCleared)
                    {
                        Fail("trial cleared flag not set");
                        return;
                    }

                    // Отдельный сценарий твиста: сцена с нитью, флаг, камера возвращается.
                    if (CutsceneDirector.Instance == null)
                    {
                        Fail("cutscene director missing for reveal test");
                        return;
                    }

                    GameSession.PuppeteerRevealed = false;
                    Debug.Log(Marker + " trial cleared, testing the Puppeteer reveal scene");
                    CutsceneDirector.Instance.PlayReveal(null);
                    phase = 16;
                    phaseStarted = now;
                    return;
                }

                if (phase == 16 && now - phaseStarted >= 1.5)
                {
                    if (!CutsceneDirector.IsPlaying)
                    {
                        Fail("Puppeteer reveal scene did not start");
                        return;
                    }

                    phase = 17;
                    phaseStarted = now;
                    return;
                }

                if (phase == 17 && now - phaseStarted >= 15.0)
                {
                    if (CutsceneDirector.IsPlaying)
                    {
                        Fail("Puppeteer reveal scene is stuck");
                        return;
                    }

                    if (!GameSession.PuppeteerRevealed)
                    {
                        Fail("Puppeteer reveal flag was not set");
                        return;
                    }

                    Debug.Log(Marker + " reveal scene ok, entering Act II workshop");
                    GameBootstrap.GoToLevel("workshop");
                    phase = 18;
                    phaseStarted = now;
                    return;
                }

                if (phase == 18 && now - phaseStarted >= 5.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "workshop")
                    {
                        Fail("workshop level did not load: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || boss.BossId != "boss.puppeteer")
                    {
                        Fail("Puppeteer is not present: " + (boss != null ? boss.BossId : "none"));
                        return;
                    }

                    Debug.Log(Marker + " workshop loaded, killing the Puppeteer");
                    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 19;
                    phaseStarted = now;
                    return;
                }

                if (phase == 19 && now - phaseStarted >= 1.5)
                {
                    if (!GameSession.PuppeteerDefeated)
                    {
                        Fail("Puppeteer defeated flag was not set");
                        return;
                    }

                    Debug.Log(Marker + " Puppeteer defeated, waiting for Act II credits");
                    phase = 20;
                    phaseStarted = now;
                    return;
                }

                if (phase == 20 && now - phaseStarted >= 20.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "ice")
                    {
                        Fail("Act III `ice` did not load: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    if (!GameSession.Act3Started)
                    {
                        Fail("Act3Started flag not set after the Act II card");
                        return;
                    }

                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || boss.BossId != "boss.black")
                    {
                        Fail("Mr. Black is not present on ice: " + (boss != null ? boss.BossId : "none"));
                        return;
                    }

                    Debug.Log(Marker + " Act III ice loaded, killing Mr. Black");
                    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 21;
                    phaseStarted = now;
                    return;
                }

                if (phase == 21 && now - phaseStarted >= 12.0)
                {
                    if (!GameSession.BlackDefeated || !GameSession.RelicGlasses)
                    {
                        Fail("Mr. Black flags are not set (black=" + GameSession.BlackDefeated +
                             " glasses=" + GameSession.RelicGlasses + ")");
                        return;
                    }

                    Debug.Log(Marker + " Mr. Black defeated, glasses acquired; going to the corridor");
                    GameBootstrap.GoToLevel("corridor");
                    phase = 22;
                    phaseStarted = now;
                    return;
                }

                if (phase == 22 && now - phaseStarted >= 6.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "corridor")
                    {
                        Fail("Act III `corridor` did not load");
                        return;
                    }

                    Debug.Log(Marker + " corridor loaded, going to the cabinet");
                    GameBootstrap.GoToLevel("cabinet");
                    phase = 23;
                    phaseStarted = now;
                    return;
                }

                if (phase == 23 && now - phaseStarted >= 5.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "cabinet")
                    {
                        Fail("Act III `cabinet` did not load");
                        return;
                    }

                    BossPuppet boss = BossPuppet.Active;
                    if (boss == null || boss.BossId != "boss.director")
                    {
                        Fail("The true-form Puppeteer is not present: " + (boss != null ? boss.BossId : "none"));
                        return;
                    }

                    ParallaxBackdrop backdrop = ParallaxBackdrop.Active;
                    if (backdrop == null || !backdrop.HasDirectorArena)
                    {
                        Fail("Final arena backdrop env/bg_director_arena.png was not loaded in the Cabinet");
                        return;
                    }
                    if (backdrop.DirectorArenaWeight < 0.98f)
                    {
                        Fail("Director arena crossfade did not reach 1.0: " + backdrop.DirectorArenaWeight.ToString("0.00"));
                        return;
                    }
                    if (!ValidateWideBackdrop("cabinet"))
                    {
                        return;
                    }

                    if (!ValidateDepthWings("cabinet"))
                    {
                        return;
                    }
                    Debug.Log(Marker + " director arena backdrop active, weight=" + backdrop.DirectorArenaWeight.ToString("0.00"));
                    Debug.Log(Marker + " cabinet loaded, killing boss.director | " + GameSession.TrueEndingReport());
                    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
                    phase = 24;
                    phaseStarted = now;
                    return;
                }

                if (phase == 24 && now - phaseStarted >= 1.5)
                {
                    if (!GameSession.DirectorDefeated)
                    {
                        Fail("DirectorDefeated flag was not set");
                        return;
                    }

                    Debug.Log(Marker + " director defeated, waiting for the finale cards");
                    phase = 25;
                    phaseStarted = now;
                    return;
                }

                if (phase == 25 && now - phaseStarted >= 35.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "tutorial")
                    {
                        Fail("finale did not return to the demo loop: " +
                             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
                        return;
                    }

                    if (!GameSession.FinaleSeen)
                    {
                        Fail("FinaleSeen flag was not set after the credits");
                        return;
                    }

                    if (GameSession.PuppeteerDefeated || GameSession.BlackDefeated)
                    {
                        Fail("run was not reset after the finale");
                        return;
                    }

                    // Карта мира: 9 комнат, выбор локации, закрытие.
                    if (!WorldMap.OpenForTest())
                    {
                        Fail("world map did not open");
                        return;
                    }

                    if (WorldMap.NodeCount != 9)
                    {
                        Fail("world map node count = " + WorldMap.NodeCount + ", expected 9");
                        WorldMap.CloseForTest();
                        return;
                    }

                    if (!WorldMap.SelectForTest("cabinet") || WorldMap.SelectedId != "cabinet")
                    {
                        Fail("world map cannot select cabinet");
                        WorldMap.CloseForTest();
                        return;
                    }

                    WorldMap.CloseForTest();
                    if (WorldMap.IsOpen)
                    {
                        Fail("world map did not close");
                        return;
                    }

                    // Архив зала: вкладки врагов/боссов и статы забега.
                    BestiaryPanel archive = BestiaryPanel.Instance != null
                        ? BestiaryPanel.Instance
                        : BestiaryPanel.Create();
                    if (archive == null)
                    {
                        Fail("bestiary panel was not created");
                        return;
                    }

                    archive.OpenForTest(BestiaryPanel.Tab.Enemies);
                    if (archive.EntryCount < 13)
                    {
                        Fail("bestiary enemies = " + archive.EntryCount + ", expected >= 13");
                        archive.CloseForTest();
                        return;
                    }

                    archive.SetTabForTest(BestiaryPanel.Tab.Bosses);
                    if (archive.EntryCount < 7)
                    {
                        Fail("bestiary bosses = " + archive.EntryCount + ", expected >= 7");
                        archive.CloseForTest();
                        return;
                    }

                    archive.SetTabForTest(BestiaryPanel.Tab.Run);
                    if (RunStats.FormatTime(3725f) != "1:02:05")
                    {
                        Fail("run stats format = " + RunStats.FormatTime(3725f));
                        archive.CloseForTest();
                        return;
                    }

                    // Достижения «Аплодисменты»: реестр, выдача, тост и вкладка наград.
                    Achievements.AutoEvaluate = false;
                    if (Achievements.Total < 15)
                    {
                        Fail("achievements total = " + Achievements.Total + ", expected >= 15");
                        archive.CloseForTest();
                        return;
                    }

                    if (!Achievements.IsUnlocked("first_fall") && !Achievements.GrantForTest("first_fall"))
                    {
                        Fail("achievement first_fall could not be granted");
                        archive.CloseForTest();
                        return;
                    }

                    if (!Achievements.IsUnlocked("first_fall"))
                    {
                        Fail("achievement first_fall is not unlocked");
                        archive.CloseForTest();
                        return;
                    }

                    if (!Achievements.ShowToastForTest("first_fall"))
                    {
                        Fail("achievement toast could not be shown");
                        archive.CloseForTest();
                        return;
                    }

                    archive.SetTabForTest(BestiaryPanel.Tab.Achievements);
                    if (!archive.IsAchievementsTab || archive.RewardCount < 15)
                    {
                        Fail("achievements tab: active=" + archive.IsAchievementsTab +
                             " rewards=" + archive.RewardCount);
                        archive.CloseForTest();
                        return;
                    }

                    Achievements.AutoEvaluate = true;
                    archive.CloseForTest();

                    finished = true;
                    Debug.Log(Marker + " PASS in " + (now - startedAt).ToString("0.0") + "s | " + tutorialReport +
                              " | arena ok | " + foyerReport +
                              " | boss intro cutscene ok | victory + hub + trader + shop ok | movement kit ok" +
                              " | opera + Richter + relic ok | circus + Bonnie + ticket ok | trial room ok" +
                              " | book + reveal scene ok | act2 workshop ok | act3 ice + black + glasses ok" +
                              " | act3 corridor + cabinet + director ok | finale cards + demo reset ok" +
                              " | map + archive + achievements ok | trueEnding=" + GameSession.TrueEnding);
                    Finish(0);
                }

                if (phase >= 5 && elapsed > 300.0)
                {
                    Fail("act timeout (phase " + phase + ")");
                }
            }
            catch (System.Exception e)
            {
                Fail("smoke test threw: " + e.GetType().Name + ": " + e.Message);
            }
        }

        static bool ValidateTutorial(double elapsed)
        {
            GameContext ctx = Game.Ctx;
            if (ctx == null)
            {
                Fail("Game.Ctx is null — bootstrap did not run");
                return false;
            }

            if (ctx.Level == null)
            {
                Fail("level was not built");
                return false;
            }

            if (ctx.Player == null)
            {
                Fail("player was not spawned");
                return false;
            }

            if (ctx.Hud == null || ctx.Audio == null)
            {
                Fail("services missing (camera/hud/audio)");
                return false;
            }

            if (ctx.Camera == null || ctx.Camera.Camera == null)
            {
                Fail("camera missing");
                return false;
            }

            if (!SaveManager.SelfTest())
            {
                Fail("save roundtrip failed");
                return false;
            }

            if (GameSession.Pips != GameSession.MaxPips || GameSession.MaxPips != 20)
            {
                Fail("hearts wrong: " + GameSession.Pips + "/" + GameSession.MaxPips);
                return false;
            }

            if (ctx.Player.Ammo != ctx.Player.MaxAmmo)
            {
                Fail("ammo not initialised: " + ctx.Player.Ammo + "/" + ctx.Player.MaxAmmo);
                return false;
            }

            if (ctx.Player.Heals != ctx.Player.MaxHeals)
            {
                Fail("heals not initialised: " + ctx.Player.Heals + "/" + ctx.Player.MaxHeals);
                return false;
            }

            if (GameSession.Souls != 0)
            {
                Fail("souls should start at 0, got " + GameSession.Souls);
                return false;
            }

            Vector2 pos = ctx.Player.transform.position;
            if (pos.y < 0.5f)
            {
                Fail("player fell through the floor (y=" + pos.y.ToString("0.00") + ")");
                return false;
            }

            Camera cam = ctx.Camera != null ? ctx.Camera.Camera : null;
            if (cam == null)
            {
                Fail("camera missing");
                return false;
            }

            Vector3 camPos = cam.transform.position;
            if (Mathf.Abs(camPos.z + 10f) > 0.75f)
            {
                Fail("camera z wrong: " + camPos.z.ToString("0.00"));
                return false;
            }

            if (Mathf.Abs(camPos.x - pos.x) > 6f || Mathf.Abs(camPos.y - pos.y) > 5f)
            {
                Fail("camera not following player: cam=" + camPos.x.ToString("0.0") + "," + camPos.y.ToString("0.0") +
                     " player=" + pos.x.ToString("0.0") + "," + pos.y.ToString("0.0"));
                return false;
            }

            if (!ValidateWideBackdrop("tutorial"))
            {
                return false;
            }

            if (!ValidateDepthWings("tutorial"))
            {
                return false;
            }

            // Сквозной тест урона: 20 -> 17.
            int before = GameSession.Pips;
            HitInfo hit = HitInfo.Make(3, pos, Vector2.right, 3f, HitKind.Enemy);
            ctx.Player.ReceiveAttack(hit, null);
            if (GameSession.Pips != before - 3)
            {
                Fail("damage path broken: " + before + " -> " + GameSession.Pips);
                return false;
            }

            if (!GameAudio.HasTheme("theme_tutorial") || GameAudio.CurrentTheme != "theme_tutorial")
            {
                Fail("tutorial music is not playing (theme=" + GameAudio.CurrentTheme + ")");
                return false;
            }

            if (!NoExceptions("tutorial"))
            {
                return false;
            }

            tutorialReport = "level=" + ctx.Level.Def.Id +
                             " size=" + ctx.Level.Width + "x" + ctx.Level.Height +
                             " enemies=" + ctx.Level.Enemies.Count +
                             " player=" + pos.x.ToString("0.0") + "," + pos.y.ToString("0.0") +
                             " hearts=" + GameSession.Pips +
                             " boot=" + elapsed.ToString("0.0") + "s";
            return true;
        }

        static void ValidateArena(double elapsed)
        {
            GameContext ctx = Game.Ctx;

            if (ctx == null || ctx.Level == null)
            {
                Fail("arena level was not built");
                return;
            }

            if (ctx.Level.Def.Id != "arena")
            {
                Fail("level transition failed: current=" + ctx.Level.Def.Id);
                return;
            }

            if (ctx.Player == null)
            {
                Fail("player missing after transition");
                return;
            }

            if (ctx.Level.Enemies.Count < 3)
            {
                Fail("arena enemies missing: " + ctx.Level.Enemies.Count);
                return;
            }

            Vector2 pos = ctx.Player.transform.position;
            if (pos.y < 0.5f)
            {
                Fail("player fell out of the arena (y=" + pos.y.ToString("0.00") + ")");
                return;
            }

            if (!ValidateWideBackdrop("arena"))
            {
                return;
            }

            if (!NoExceptions("arena"))
            {
                return;
            }

            phase = 2;
            phaseStarted = EditorApplication.timeSinceStartup;
            Debug.Log(Marker + " arena ok, going to foyer");
            GameBootstrap.GoToLevel("foyer");
        }

        static void ValidateFoyer(double elapsed)
        {
            GameContext ctx = Game.Ctx;

            if (ctx == null || ctx.Level == null)
            {
                Fail("foyer level was not built");
                return;
            }

            if (ctx.Level.Def.Id != "foyer")
            {
                Fail("foyer transition failed: current=" + ctx.Level.Def.Id);
                return;
            }

            if (ctx.Player == null)
            {
                Fail("player missing in foyer");
                return;
            }

            if (ctx.Level.Enemies.Count < 5)
            {
                Fail("foyer enemies missing: " + ctx.Level.Enemies.Count);
                return;
            }

            if (!LevelHasKind(ctx, EnemyKind.Usher) || !LevelHasKind(ctx, EnemyKind.Porter))
            {
                Fail("foyer does not use its unique bestiary (usher/porter)");
                return;
            }

            BossPuppet boss = BossPuppet.Active;
            if (boss == null)
            {
                Fail("boss Administrator was not spawned");
                return;
            }

            if (boss.MaxPips <= 0 || boss.Pips != boss.MaxPips)
            {
                Fail("boss health wrong: " + boss.Pips + "/" + boss.MaxPips);
                return;
            }

            Vector2 pos = ctx.Player.transform.position;
            if (pos.y < 0.5f)
            {
                Fail("player fell out of the foyer (y=" + pos.y.ToString("0.00") + ")");
                return;
            }

            Camera cam = Game.Camera != null ? Game.Camera.Camera : null;
            if (cam == null || Mathf.Abs(cam.orthographicSize - ctx.Level.Def.CameraSize) > 0.6f)
            {
                Fail("camera size wrong in foyer: " + (cam != null ? cam.orthographicSize.ToString("0.00") : "no camera") +
                     " expected " + ctx.Level.Def.CameraSize.ToString("0.00"));
                return;
            }

            if (!ValidateWideBackdrop("foyer"))
            {
                return;
            }

            if (!ValidateDepthWings("foyer"))
            {
                return;
            }

            if (!NoExceptions("foyer"))
            {
                return;
            }

            foyerReport = "foyer boss=" + boss.BossId +
                          " hp=" + boss.Pips + "/" + boss.MaxPips +
                          " enemies=" + ctx.Level.Enemies.Count +
                          " player=" + pos.x.ToString("0.0") + "," + pos.y.ToString("0.0");

            // Подходим к боссу: должна запуститься кат-сцена входа (рамки + фокус камеры).
            ctx.Player.transform.position = new Vector3(104f, 4.2f, 0f);
            if (Game.Camera != null)
            {
                Game.Camera.SnapToTarget();
            }

            phase = 3;
            phaseStarted = EditorApplication.timeSinceStartup;
            Debug.Log(Marker + " foyer ok, checking boss intro cutscene");
        }

        /// <summary>Есть ли на уровне живой враг нужного вида (проверка бестиария по локациям).</summary>
        static bool LevelHasKind(GameContext ctx, EnemyKind kind)
        {
            if (ctx == null || ctx.Level == null || ctx.Level.Enemies == null)
            {
                return false;
            }

            for (int i = 0; i < ctx.Level.Enemies.Count; i++)
            {
                PuppetEnemy enemy = ctx.Level.Enemies[i] as PuppetEnemy;
                if (enemy != null && enemy.IsAlive && enemy.Kind == kind)
                {
                    return true;
                }
            }

            return false;
        }

        /// <summary>Убивает всех живых врагов текущего уровня (для проверки волн испытания).</summary>
        static void KillAllEnemies(GameContext ctx)
        {
            if (ctx == null || ctx.Level == null)
            {
                return;
            }

            List<IEnemy> enemies = ctx.Level.Enemies;
            for (int i = 0; i < enemies.Count; i++)
            {
                IEnemy enemy = enemies[i];
                if (enemy == null || !enemy.IsAlive)
                {
                    continue;
                }

                // Ranged-тип проходит сквозь щит смотрителя арены — иначе волна 2 зависает.
                enemy.TryTakeHit(HitInfo.Make(9999, enemy.Position, Vector2.right, 0f, HitKind.Ranged));
            }
        }

        /// <summary>Финальная дверь акта должна существовать и быть разблокирована после Бонни.</summary>
        static bool FinalDoorUnlocked(GameContext ctx)
        {
            Door[] doors = Object.FindObjectsByType<Door>(FindObjectsSortMode.None);
            for (int i = 0; i < doors.Length; i++)
            {
                Door door = doors[i];
                if (door != null && door.NextLevel == "end")
                {
                    return door.CanInteract(ctx.Player);
                }
            }

            return false;
        }

        /// <summary>Проверка интерактивных декораций: срезаемый занавес и переключаемый софит.</summary>
        static bool ValidateDecorations(GameContext ctx)
        {
            CurtainProp curtain = FindFirst<CurtainProp>();
            if (curtain == null)
            {
                Fail("interactive curtain missing in foyer");
                return false;
            }

            if (curtain.IsCut)
            {
                Fail("curtain is already cut before test");
                return false;
            }

            curtain.Interact(ctx.Player);
            if (!curtain.IsCut || !GameSession.CurtainCut)
            {
                Fail("curtain did not get cut by interaction");
                return false;
            }

            if (GameSession.CutCurtains.Count == 0 || !GameSession.Box13Found)
            {
                Fail("foyer curtain secret did not register (box13/cut set)");
                return false;
            }

            SpotlightProp spot = FindFirst<SpotlightProp>();
            if (spot == null)
            {
                Fail("interactive spotlight missing in foyer");
                return false;
            }

            int stateBefore = spot.State;
            float intensityBefore = spot.CurrentIntensity;
            spot.Interact(ctx.Player);
            if (spot.State == stateBefore)
            {
                Fail("spotlight state did not change");
                return false;
            }

            if (Mathf.Abs(spot.CurrentIntensity - intensityBefore) < 0.01f)
            {
                Fail("spotlight light did not change (intensity " + spot.CurrentIntensity.ToString("0.00") + ")");
                return false;
            }

            Debug.Log(Marker + " decorations ok (curtain cut, spotlight switched)");
            return true;
        }

        static T FindFirst<T>() where T : Object
        {
            T[] all = Object.FindObjectsByType<T>(FindObjectsSortMode.None);
            return all.Length > 0 ? all[0] : null;
        }

        /// <summary>Поклон и программки-лор в хабе: интерактив меняет состояние и открывает LorePanel.</summary>
        static bool ValidateInteractables(GameContext ctx)
        {
            BowSpot bow = FindFirst<BowSpot>();
            if (bow == null)
            {
                Fail("bow spot missing in the hub");
                return false;
            }

            int bowsBefore = GameSession.Bows;
            bow.Interact(ctx.Player);
            if (GameSession.Bows != bowsBefore + 1)
            {
                Fail("bow interaction did not count");
                return false;
            }

            Playbill bill = FindFirst<Playbill>();
            if (bill == null)
            {
                Fail("playbill missing in the hub");
                return false;
            }

            bill.Interact(ctx.Player);
            if (!LorePanel.IsOpen)
            {
                Fail("playbill did not open the lore panel");
                return false;
            }

            LorePanel.Instance.Close();
            if (LorePanel.IsOpen)
            {
                Fail("lore panel did not close");
                return false;
            }

            Debug.Log(Marker + " bow + playbill ok");
            return true;
        }

        /// <summary>Phase 6: три парирования подряд → «Овация из темноты» (12 с ускоренной перезарядки).</summary>
        static bool ValidateOvation(PlayerController player)
        {
            HallVoice.Reset();
            HallVoice.OnParry();
            HallVoice.OnParry();
            HallVoice.OnParry();
            if (!player.OvationActive || player.OvationTimeLeft < 11f)
            {
                Fail("ovation buff not granted after 3 parries: active=" + player.OvationActive +
                     " left=" + player.OvationTimeLeft.ToString("0.0"));
                return false;
            }

            Debug.Log(Marker + " ovation ok (3 parries -> quick reload " + player.OvationTimeLeft.ToString("0.0") + "s)");
            return true;
        }

        /// <summary>Phase 5: «Нитяное дыхание» — второй прыжок в воздухе (не в обучении).</summary>
        static bool ValidateAirJump(PlayerController player)
        {
            FieldInfo velField = typeof(PlayerController).GetField("velocity",
                BindingFlags.Instance | BindingFlags.NonPublic);
            FieldInfo airField = typeof(PlayerController).GetField("airJumpsLeft",
                BindingFlags.Instance | BindingFlags.NonPublic);
            if (velField == null || airField == null)
            {
                Fail("air jump fields not found (Phase 5 contract changed?)");
                return false;
            }

            Vector2 oldVelocity = (Vector2)velField.GetValue(player);
            int oldAir = (int)airField.GetValue(player);
            airField.SetValue(player, 1);
            Invoke(player, "DoAirJump");
            float jumpY = player.Velocity.y;
            bool ok = jumpY > 10f && player.AirJumpsLeft == 0;

            velField.SetValue(player, oldVelocity);
            airField.SetValue(player, oldAir);

            if (!ok)
            {
                Fail("air jump did not launch: vy=" + jumpY.ToString("0.0") + " left=" + player.AirJumpsLeft);
                return false;
            }

            Debug.Log(Marker + " air jump ok (vy=" + jumpY.ToString("0.0") + ", second jump in air)");
            return true;
        }

        /// <summary>«Билет в никуда»: смертельный удар оставляет героя с одним сердцем.</summary>
        static bool ValidateTicketSave(PlayerController player)
        {
            bool hadTicket = GameSession.RelicTicket;
            bool wasUsed = GameSession.TicketUsed;
            int savedPips = GameSession.Pips;

            GameSession.RelicTicket = true;
            GameSession.TicketUsed = false;
            GameSession.Pips = GameSession.PipsPerHeart;

            Invoke(player, "TakeDamage",
                HitInfo.Make(9999, player.Position, Vector2.right, 0f, HitKind.Enemy));

            bool ok = !player.IsDead
                      && GameSession.Pips == GameSession.PipsPerHeart
                      && GameSession.TicketUsed;

            GameSession.Pips = savedPips > 0 ? savedPips : GameSession.MaxPips;
            GameSession.RelicTicket = hadTicket;
            GameSession.TicketUsed = wasUsed;

            if (!ok)
            {
                Fail("ticket second wind did not save the player");
                return false;
            }

            Debug.Log(Marker + " ticket second wind ok");
            return true;
        }

        /// <summary>Дальняя атака: каст без сильного удара стреляет и тратит патрон.</summary>
        static bool ValidateRangedAttack(PlayerController player)
        {
            int ammoBefore = player.Ammo;
            if (ammoBefore <= 0)
            {
                Fail("no ammo to test the ranged attack");
                return false;
            }

            Invoke(player, "StartRanged");
            if (player.State != ActionState.Ranged)
            {
                Fail("ranged state not entered: " + player.State);
                return false;
            }

            Invoke(player, "RangedMove", 0.6f);
            if (player.State == ActionState.Ranged)
            {
                Fail("ranged cast did not finish");
                return false;
            }

            if (player.Ammo != ammoBefore - 1)
            {
                Fail("ranged shot did not spend ammo: " + ammoBefore + " -> " + player.Ammo);
                return false;
            }

            Debug.Log(Marker + " ranged attack ok (shot from under the cloak)");
            return true;
        }

        /// <summary>Проверка меню паузы и настроек (громкость/окно) через публичный API.</summary>
        static bool ValidatePauseMenu(GameContext ctx)
        {
            PauseMenu pause = ctx.Pause;
            if (pause == null)
            {
                Fail("pause menu missing");
                return false;
            }

            float previousVolume = AudioListener.volume;
            pause.SetPaused(true);
            if (!TimeFx.Suspended)
            {
                Fail("pause did not suspend the game");
                return false;
            }

            pause.SetVolume(0.35f);
            if (Mathf.Abs(AudioListener.volume - 0.35f) > 0.01f)
            {
                Fail("volume setting did not apply: " + AudioListener.volume.ToString("0.00"));
                return false;
            }

            pause.ToggleFullscreen();
            pause.ToggleFullscreen();
            pause.SetVolume(previousVolume);
            pause.SetPaused(false);
            if (TimeFx.Suspended)
            {
                Fail("pause did not resume the game");
                return false;
            }

            Debug.Log(Marker + " pause/settings ok");
            return true;
        }

        /// <summary>
        /// Проверка приседа/подката/атаки вниз без ввода: вызываем внутренние шаги героя
        /// и смотрим состояние, высоту коллайдера и скорость.
        /// </summary>
        static bool ValidateMovementKit(PlayerController player)
        {
            BoxCollider2D col = player.GetComponent<BoxCollider2D>();
            if (col == null)
            {
                Fail("player collider missing");
                return false;
            }

            GameInput.MoveX = 0f;
            GameInput.MoveY = -1f;
            Invoke(player, "StartCrouch");
            if (player.State != ActionState.Crouch)
            {
                Fail("crouch state not entered: " + player.State);
                return false;
            }

            if (col.size.y > 1.4f)
            {
                Fail("crouch collider height wrong: " + col.size.y.ToString("0.00"));
                return false;
            }

            GameInput.MoveX = 1f;
            Invoke(player, "StartSlide");
            if (player.State != ActionState.Slide)
            {
                Fail("slide state not entered: " + player.State);
                return false;
            }

            Invoke(player, "SlideMove", 1.0f);
            if (player.State == ActionState.Slide)
            {
                Fail("slide did not finish");
                return false;
            }

            GameInput.MoveX = 0f;
            GameInput.MoveY = 0f;
            Invoke(player, "StandNormal");
            if (col.size.y < 1.7f)
            {
                Fail("stand height not restored: " + col.size.y.ToString("0.00"));
                return false;
            }

            Invoke(player, "StartDownAttack");
            if (player.State != ActionState.DownAttack)
            {
                Fail("down attack state not entered: " + player.State);
                return false;
            }

            if (player.Velocity.y > -1f)
            {
                Fail("down attack velocity not downward: " + player.Velocity.y.ToString("0.0"));
                return false;
            }

            Invoke(player, "StandNormal");
            Debug.Log(Marker + " movement kit ok (crouch/slide/plunge)");
            return true;
        }

        static object Invoke(PlayerController player, string method, params object[] args)
        {
            MethodInfo info = typeof(PlayerController).GetMethod(method,
                BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
            return info != null ? info.Invoke(player, args) : null;
        }

        /// <summary>Phase 4A: QA широкой панорамы и безопасного сдвига фона (HasWideBackdrop/BackdropShift*).</summary>
        static bool ValidateWideBackdrop(string where)
        {
            ParallaxBackdrop backdrop = ParallaxBackdrop.Active;
            if (backdrop == null || !backdrop.UsesNewArt)
            {
                Fail("new-art backdrop missing in " + where);
                return false;
            }

            if (!backdrop.HasWideBackdrop)
            {
                Fail("wide backdrop was not loaded in " + where + " (HasWideBackdrop=false)");
                return false;
            }

            if (backdrop.BackdropShiftLimitX <= 2.0f)
            {
                Fail("wide backdrop margin missing in " + where + ": shiftLimit=" + backdrop.BackdropShiftLimitX.ToString("0.00"));
                return false;
            }

            if (Mathf.Abs(backdrop.BackdropShiftX) > backdrop.BackdropShiftLimitX + 0.01f)
            {
                Fail("backdrop parallax shift exceeds safe margin in " + where + ": shift=" +
                     backdrop.BackdropShiftX.ToString("0.00") + " limit=" + backdrop.BackdropShiftLimitX.ToString("0.00"));
                return false;
            }

            Debug.Log(Marker + " wide backdrop in " + where + ": key=" + backdrop.BackdropKey +
                      " shiftX=" + backdrop.BackdropShiftX.ToString("0.00") +
                      " limit=" + backdrop.BackdropShiftLimitX.ToString("0.00"));
            return true;
        }

        /// <summary>Phase 4: world-space foreground-крылья созданы и стоят на полу.</summary>
        static bool ValidateDepthWings(string where)
        {
            DepthWings wings = DepthWings.Active;
            if (wings == null || wings.Count < 2)
            {
                Fail("depth wings missing in " + where + " (count=" + (wings != null ? wings.Count : 0) + ")");
                return false;
            }

            Debug.Log(Marker + " depth wings in " + where + ": count=" + wings.Count);
            return true;
        }

        static bool NoExceptions(string where)
        {
            int exceptionCount = 0;
            for (int i = 0; i < errors.Count; i++)
            {
                if (errors[i].StartsWith("Exception"))
                {
                    exceptionCount++;
                }
            }

            if (exceptionCount > 0)
            {
                Fail("exceptions during " + where + ": " + errors[0]);
                return false;
            }

            return true;
        }

        static void Fail(string reason)
        {
            Debug.LogError(Marker + " FAIL: " + reason);
            Finish(1);
        }

        static void Finish(int code)
        {
            finished = true;
            EditorApplication.update -= Tick;
            Application.logMessageReceived -= OnLog;
            SessionState.SetBool(PendingKey, false);

            // Даём логу дописаться на диск перед выходом.
            System.Threading.Thread.Sleep(400);
            EditorApplication.Exit(code);
        }
    }
}
