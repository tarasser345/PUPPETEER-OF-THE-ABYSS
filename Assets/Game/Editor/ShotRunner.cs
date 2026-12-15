using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// РЎРЅРёРјР°РµС‚ СЃРєСЂРёРЅС€РѕС‚С‹ РёРіСЂС‹ Р±РµР· РѕРєРЅР° (batchmode СЃ РіСЂР°С„РёРєРѕР№) РґР»СЏ РІРёР·СѓР°Р»СЊРЅРѕР№ РїСЂРѕРІРµСЂРєРё.
    /// Р РµРЅРґРµСЂРёС‚ СЃС†РµРЅСѓ РІ RenderTexture Рё СЃРѕС…СЂР°РЅСЏРµС‚ PNG, С‡С‚РѕР±С‹ РЅРµ Р·Р°РІРёСЃРµС‚СЊ РѕС‚ ScreenCapture.
    /// Р—Р°РїСѓСЃРє: Tools/verify_shots.ps1.
    /// </summary>
    [InitializeOnLoad]
    public static class ShotRunner
    {
        const string Marker = "[SHOT-RUNNER]";
        const string PendingKey = "potb.shots.pending";
        const int Width = 1600;
        const int Height = 900;

        static bool subscribed;
        static int stage;
        static double startedAt;

        static ShotRunner()
        {
            if (!SessionState.GetBool(PendingKey, false))
            {
                return;
            }

            if (!Application.isBatchMode)
            {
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
            EditorApplication.update += Tick;
            Debug.Log(Marker + " armed");
        }

        public static void RunFromCommandLine()
        {
            SessionState.SetBool(PendingKey, true);
            // Детерминированный прогон: не подхватываем чекпоинт от прошлого запуска.
            SaveManager.Clear();
            Directory.CreateDirectory(OutFolder);
            EditorSceneManager.OpenScene("Assets/Game/Scenes/01_Tutorial.unity");
            Debug.Log(Marker + " entering play mode");
            EditorApplication.EnterPlaymode();
        }

        static string OutFolder
        {
            get { return Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Tools", "shots"); }
        }

        static void Tick()
        {
            if (!EditorApplication.isPlaying)
            {
                return;
            }

            double now = EditorApplication.timeSinceStartup;
            if (startedAt <= 0.0)
            {
                startedAt = now;
                return;
            }

            try
            {
                double elapsed = now - startedAt;

                if (stage == 0 && elapsed >= 4.2)
                {
                    Capture("01_tutorial");
                    stage = 1;
                }
                else if (stage == 1 && elapsed >= 5.0)
                {
                    GameBootstrap.GoToLevel("foyer");
                    stage = 2;
                }
                else if (stage == 2 && elapsed >= 9.0)
                {
                    Capture("02_foyer");
                    stage = 3;
                }
                else if (stage == 3 && elapsed >= 9.4)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(100f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 4;
                }
                else if (stage == 4 && elapsed >= 10.6)
                {
                    Capture("03_foyer_boss");
                    stage = 5;
                }
                else if (stage == 5 && elapsed >= 10.9)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(124f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 6;
                }
                else if (stage == 6 && elapsed >= 12.2)
                {
                    Capture("04_foyer_door");
                    stage = 7;
                }
                else if (stage == 7 && elapsed >= 13.0)
                {
                    GameSession.BossDefeated = true;
                    GameBootstrap.GoToLevel("foyer");
                    stage = 8;
                }
                else if (stage == 8 && elapsed >= 17.0)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(9f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 9;
                }
                else if (stage == 9 && elapsed >= 17.6)
                {
                    Capture("05_foyer_hub");
                    stage = 10;
                }
                else if (stage == 10 && elapsed >= 18.0)
                {
                    TraderKris trader = TraderKris.Current;
                    if (trader != null && Game.Player != null)
                    {
                        trader.Interact(Game.Player);
                    }

                    stage = 101;
                }
                else if (stage == 101 && elapsed >= 18.5)
                {
                    CaptureWithUI("06_kris_menu");
                    if (KrisMenu.Instance != null)
                    {
                        KrisMenu.Instance.OpenShopForTest();
                    }

                    stage = 102;
                }
                else if (stage == 102 && elapsed >= 19.2)
                {
                    CaptureWithUI("06_shop");
                    stage = 12;
                }
                else if (stage == 12 && elapsed >= 19.8)
                {
                    if (ShopUI.Instance != null)
                    {
                        ShopUI.Instance.Close();
                    }

                    if (Game.Ctx != null && Game.Ctx.Pause != null)
                    {
                        Game.Ctx.Pause.SetPaused(true);
                    }

                    stage = 13;
                }
                else if (stage == 13 && elapsed >= 20.6)
                {
                    CaptureWithUI("07_pause");
                    if (Game.Ctx != null && Game.Ctx.Pause != null)
                    {
                        Game.Ctx.Pause.OpenSettings();
                    }

                    stage = 14;
                }
                else if (stage == 14 && elapsed >= 21.2)
                {
                    CaptureWithUI("08_settings");
                    if (Game.Ctx != null && Game.Ctx.Pause != null)
                    {
                        Game.Ctx.Pause.SetPaused(false);
                    }

                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(33f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 15;
                }
                else if (stage == 15 && elapsed >= 22.2)
                {
                    Capture("09_curtain");
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(27f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    // Phase 6: новый LorePanel афиши + «Режиссёрская правка» (kris уже повален).
                    LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
                    panel.Open("poster.kris.title", "poster.kris.lore");
                    if (GameSession.BossDefeated)
                    {
                        panel.SetBody(L.T("poster.kris.lore") + "\n\n" + L.T("poster.after.heading")
                                      + "\n" + L.T("poster.kris.after"));
                    }

                    stage = 151;
                }
                else if (stage == 151 && elapsed >= 23.2)
                {
                    CaptureWithUI("09b_poster_lore");
                    if (LorePanel.Instance != null)
                    {
                        LorePanel.Instance.Close();
                    }

                    stage = 16;
                }
                else if (stage == 16 && elapsed >= 23.2)
                {
                    Capture("10_spotlight");
                    GameSession.RelicMonocle = true;
                    GameSession.BossDefeated = false;
                    GameBootstrap.GoToLevel("foyer");
                    stage = 17;
                }
                else if (stage == 17 && elapsed >= 27.6)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(104f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 18;
                }
                else if (stage == 18 && elapsed >= 29.2)
                {
                    CaptureWithUI("11_cutscene");
                    stage = 181;
                }
                else if (stage == 181 && elapsed >= 34.6)
                {
                    CaptureWithUI("11b_boss_poise");
                    stage = 19;
                }
                else if (stage == 19 && elapsed >= 35.0)
                {
                    GameBootstrap.GoToLevel("opera");
                    stage = 20;
                }
                else if (stage == 20 && elapsed >= 38.5)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(106f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 21;
                }
                else if (stage == 21 && elapsed >= 39.2)
                {
                    Capture("12_opera");
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        BossPuppet boss = BossPuppet.Active;
                        float bx = boss != null ? boss.Position.x : 139.5f;
                        player.transform.position = new Vector3(bx + 3.8f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 22;
                }
                else if (stage == 22 && elapsed >= 40.0)
                {
                    Capture("13_richter");
                    GameBootstrap.GoToLevel("circus");
                    stage = 23;
                }
                else if (stage == 23 && elapsed >= 43.8)
                {
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(120f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 24;
                }
                else if (stage == 24 && elapsed >= 44.5)
                {
                    Capture("14_circus");
                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        BossPuppet boss = BossPuppet.Active;
                        float bx = boss != null ? boss.Position.x : 131.5f;
                        player.transform.position = new Vector3(bx + 3.8f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 25;
                }
                else if (stage == 25 && elapsed >= 45.3)
                {
                    Capture("15_bonnie");
                    GameBootstrap.GoToLevel("trial");
                    stage = 26;
                }
                else if (stage == 26 && elapsed >= 49.2)
                {
                    // Ждём, пока переход в комнату испытаний реально завершится:
                    // иначе камера остаётся за пределами арены и кадр выходит чёрным.
                    if (Game.Ctx == null || Game.Player == null || Game.Ctx.Level == null
                        || Game.Ctx.Level.Def.Id != "trial")
                    {
                        return;
                    }

                    PlayerController player = Game.Player;
                    if (player != null)
                    {
                        player.transform.position = new Vector3(30f, 4.2f, 0f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.SnapToTarget();
                    }

                    stage = 27;
                }
                else if (stage == 27 && elapsed >= 50.0)
                {
                    Capture("16_trial");
                    InvokePlayer("StartRanged");
                    stage = 28;
                }
                else if (stage == 28 && elapsed >= 50.15)
                {
                    Capture("17_ranged");
                    stage = 29;
                }
                else if (stage == 29 && elapsed >= 50.7)
                {
                    GameSession.Damage(3);
                    InvokePlayer("StartHeal");
                    stage = 30;
                }
                else if (stage == 30 && elapsed >= 51.15)
                {
                    Capture("18_heal");
                    InvokePlayer("HealMove", 2.0f);
                    stage = 31;
                }
                else if (stage == 31 && elapsed >= 51.45)
                {
                    Capture("19_heal_burst");
                    // Карту и архив снимаем отдельными кадрами: карте нужен кадр на fade-in.
                    WorldMap.OpenForTest();
                    stage = 32;
                }
                else if (stage == 32 && elapsed >= 51.85)
                {
                    CaptureWithUI("22_map");
                    WorldMap.CloseForTest();
                    BestiaryPanel archive = BestiaryPanel.Instance != null
                        ? BestiaryPanel.Instance
                        : BestiaryPanel.Create();
                    if (archive != null)
                    {
                        archive.OpenForTest(BestiaryPanel.Tab.Bosses);
                    }

                    stage = 33;
                }
                else if (stage == 33 && elapsed >= 52.25)
                {
                    CaptureWithUI("23_archive");
                    if (BestiaryPanel.Instance != null)
                    {
                        BestiaryPanel.Instance.SetTabForTest(BestiaryPanel.Tab.Achievements);
                        Canvas.ForceUpdateCanvases();
                        CaptureWithUI("23b_rewards");
                        BestiaryPanel.Instance.CloseForTest();
                    }

                    Time.timeScale = 1f;
                    TimeFx.Suspended = false;
                    GameBootstrap.GoToLevel("workshop");
                    stage = 34;
                }
                else if (stage == 34 && elapsed >= 56.4)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "workshop")
                    {
                        Debug.LogWarning(Marker + " workshop did not load for shots");
                    }
                    else
                    {
                        Capture("20_workshop");
                        BossPuppet boss = BossPuppet.Active;
                        PlayerController player = Game.Player;
                        if (boss != null && player != null)
                        {
                            player.transform.position = new Vector3(boss.Position.x - 3.2f, boss.Position.y, 0f);
                        }

                        if (Game.Camera != null)
                        {
                            Game.Camera.SnapToTarget();
                        }
                    }

                    stage = 35;
                }
                else if (stage == 35 && elapsed >= 57.1)
                {
                    Capture("21_puppeteer");
                    GameBootstrap.OnPuppeteerDefeated();
                    stage = 36;
                }
                else if (stage == 36 && elapsed >= 81.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx != null && ctx.Level != null && ctx.Level.Def.Id == "ice")
                    {
                        Capture("24_ice");
                        BossPuppet boss = BossPuppet.Active;
                        PlayerController player = Game.Player;
                        if (boss != null && player != null)
                        {
                            player.transform.position = new Vector3(boss.Position.x - 4f, boss.Position.y, 0f);
                        }

                        if (Game.Camera != null)
                        {
                            Game.Camera.SnapToTarget();
                        }
                    }

                    stage = 37;
                }
                else if (stage == 37 && elapsed >= 82.0)
                {
                    Capture("25_black");
                    GameBootstrap.OnBlackDefeated();
                    stage = 38;
                }
                else if (stage == 38 && elapsed >= 94.0)
                {
                    GameBootstrap.GoToLevel("corridor");
                    stage = 39;
                }
                else if (stage == 39 && elapsed >= 99.0)
                {
                    Capture("26_corridor");
                    GameBootstrap.GoToLevel("cabinet");
                    stage = 40;
                }
                else if (stage == 40 && elapsed >= 104.0)
                {
                    GameContext ctx = Game.Ctx;
                    if (ctx != null && ctx.Level != null && ctx.Level.Def.Id == "cabinet")
                    {
                        Capture("27_cabinet");
                        BossPuppet boss = BossPuppet.Active;
                        PlayerController player = Game.Player;
                        if (boss != null && player != null)
                        {
                            player.transform.position = new Vector3(boss.Position.x - 4f, boss.Position.y, 0f);
                        }

                        if (Game.Camera != null)
                        {
                            Game.Camera.SnapToTarget();
                        }
                    }

                    stage = 41;
                }
                else if (stage == 41 && elapsed >= 105.0
                         && (elapsed >= 112.0 || (LevelAmbience.Active != null && LevelAmbience.Active.DirectorWeight >= 0.99f)))
                {
                    Capture("28_director");
                    // Для демо-кадров финала выставляем условия истинной концовки.
                    GameSession.BossDefeated = true;
                    GameSession.RichterDefeated = true;
                    GameSession.BonnieDefeated = true;
                    GameSession.PuppeteerDefeated = true;
                    GameSession.BlackDefeated = true;
                    GameSession.RelicMonocle = true;
                    GameSession.RelicTicket = true;
                    GameSession.RelicGlasses = true;
                    GameSession.TrialCleared = true;
                    GameSession.Box13Found = true;
                    GameSession.OperaSecretFound = true;
                    GameSession.CircusSecretFound = true;
                    GameSession.ShadowDefeated = true;
                    GameSession.PuppeteerRevealed = true;
                    GameSession.BookRead = true;
                    // Прямой отладочный вход в финал: босс-интро может блокировать урон в кадре.
                    GameBootstrap.OnDirectorDefeated();
                    stage = 42;
                }
                else if (stage == 42 && elapsed >= 112.0)
                {
                    CaptureWithUI("29_finale");
                    stage = 43;
                }
                else if (stage == 43 && elapsed >= 116.0)
                {
                    CaptureWithUI("30_epilogue");
                    Debug.Log(Marker + " PASS");
                    Finish(0);
                }
                else if (elapsed >= 160.0)
                {
                    Debug.LogError(Marker + " TIMEOUT");
                    Finish(2);
                }
            }
            catch (System.Exception e)
            {
                Debug.LogError(Marker + " EXCEPTION " + e.GetType().Name + ": " + e.Message);
                Finish(1);
            }
        }

        /// <summary>РџРѕР»РЅС‹Р№ РєР°РґСЂ РёРіСЂС‹ РІРјРµСЃС‚Рµ СЃ UI (uGUI-РєР°РЅРІР°СЃС‹ РІ RenderTexture РєР°РјРµСЂС‹ РЅРµ РїРѕРїР°РґР°СЋС‚).</summary>
        /// <summary>
        /// РџРѕР»РЅС‹Р№ РєР°РґСЂ РІРјРµСЃС‚Рµ СЃ UI: Screen Space вЂ” Overlay РєР°РЅРІР°СЃС‹ РЅРµ РїРѕРїР°РґР°СЋС‚ РІ СЂРµРЅРґРµСЂ РєР°РјРµСЂС‹,
        /// РїРѕСЌС‚РѕРјСѓ РЅР° РІСЂРµРјСЏ РєР°РґСЂР° РїРµСЂРµРІРѕРґРёРј РёС… РІ Screen Space вЂ” Camera Рё СЂРµРЅРґРµСЂРёРј РєР°РјРµСЂСѓ РІ С‚РµРєСЃС‚СѓСЂСѓ.
        /// </summary>
        /// <summary>Вызов внутреннего шага героя для демо-кадров (анимация выстрела/хила).</summary>
        static void InvokePlayer(string method, params object[] args)
        {
            PlayerController player = Game.Player;
            if (player == null)
            {
                return;
            }

            MethodInfo info = typeof(PlayerController).GetMethod(method,
                BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
            if (info != null)
            {
                info.Invoke(player, args);
            }
        }

        static void CaptureWithUI(string name)
        {
            Camera cam = Game.Camera != null ? Game.Camera.Camera : Camera.main;
            if (cam == null)
            {
                Capture(name);
                return;
            }

            Canvas[] canvases = Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None);
            var backup = new System.Collections.Generic.List<(Canvas Canvas, RenderMode Mode, Camera WorldCamera)>();
            for (int i = 0; i < canvases.Length; i++)
            {
                Canvas c = canvases[i];
                if (c == null || c.renderMode != RenderMode.ScreenSpaceOverlay)
                {
                    continue;
                }

                // Экранное затемнение (ScreenFade, order 400) не тащим в камеру:
                // иначе чёрный оверлей перекрывает кадр во время переходов.
                if (c.sortingOrder >= 300)
                {
                    continue;
                }

                backup.Add((c, c.renderMode, c.worldCamera));
                c.renderMode = RenderMode.ScreenSpaceCamera;
                c.worldCamera = cam;
                c.planeDistance = 5f;
            }

            try
            {
                Capture(name);
            }
            finally
            {
                for (int i = 0; i < backup.Count; i++)
                {
                    Canvas c = backup[i].Canvas;
                    if (c == null)
                    {
                        continue;
                    }

                    c.renderMode = backup[i].Mode;
                    c.worldCamera = backup[i].WorldCamera;
                }
            }
        }

        static void CaptureScreen(string name)
        {
            string path = Path.Combine(OutFolder, name + ".png");
            ScreenCapture.CaptureScreenshot(path);
            Debug.Log(Marker + " screen " + path);
        }

        static void Capture(string name)
        {
            Camera cam = Game.Camera != null ? Game.Camera.Camera : Camera.main;
            if (cam == null)
            {
                Debug.LogError(Marker + " no camera");
                return;
            }

            var rt = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32);
            rt.Create();
            RenderTexture previous = RenderTexture.active;

            string levelId = Game.Ctx != null && Game.Ctx.Level != null ? Game.Ctx.Level.Def.Id : "?";
            Vector3 playerPos = Game.Player != null ? Game.Player.transform.position : new Vector3(-999f, -999f, 0f);
            Debug.Log(Marker + " capture " + name + " level=" + levelId + " player=" + playerPos.ToString("F1")
                      + " cam=" + cam.transform.position.ToString("F1"));

            cam.targetTexture = rt;
            // Phase 4: aspect для layout'а должен совпадать с RenderTexture 1600×900, а не с
            // GameView batchmode (4:3). Иначе wide-фон сдвинут по неверному margin и слева
            // остаётся полоса градиента. После Render возвращаем обычный aspect.
            cam.aspect = (float)Width / Height;

            // CinemachineConfiner считал границы камеры под aspect 4:3 (GameView batchmode).
            // После смены aspect на 1600×900 пере-ограничиваем камеру в границах уровня,
            // как это сделал бы конфайнер в настоящем 16:9-окне. Иначе вид вылезает за
            // границу комнаты и показывает служебную кирпичную стену/градиент.
            if (Game.Ctx != null && Game.Ctx.Level != null)
            {
                Bounds b = Game.Ctx.Level.Bounds;
                float halfH = cam.orthographicSize;
                float halfW = halfH * cam.aspect;
                Vector3 p = cam.transform.position;
                float minX = b.min.x + halfW;
                float maxX = b.max.x - halfW;
                float minY = b.min.y + halfH;
                float maxY = b.max.y - halfH;
                p.x = minX <= maxX ? Mathf.Clamp(p.x, minX, maxX) : b.center.x;
                p.y = minY <= maxY ? Mathf.Clamp(p.y, minY, maxY) : b.center.y;
                cam.transform.position = p;
            }

            if (ParallaxBackdrop.Active != null)
            {
                ParallaxBackdrop.Active.ForceLayoutNow();
            }
            if (LevelAmbience.Active != null)
            {
                LevelAmbience.Active.ForceLayoutNow();
            }
            // Гарантируем 2D-глубину камеры: иначе кадр может оказаться пустым/чёрным.
            Vector3 camPos = cam.transform.position;
            if (camPos.z > -1f)
            {
                camPos.z = -10f;
                cam.transform.position = camPos;
            }

            cam.Render();

            RenderTexture.active = rt;
            var tex = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
            tex.Apply();

            RenderTexture.active = previous;
            cam.targetTexture = null;
            cam.ResetAspect();

            File.WriteAllBytes(Path.Combine(OutFolder, name + ".png"), tex.EncodeToPNG());

            Object.DestroyImmediate(tex);
            rt.Release();
            Object.DestroyImmediate(rt);
            Debug.Log(Marker + " saved " + name);
        }

        static void Finish(int code)
        {
            EditorApplication.update -= Tick;
            SessionState.SetBool(PendingKey, false);
            Debug.Log(Marker + " finishing with " + code);
            System.Threading.Thread.Sleep(300);
            EditorApplication.Exit(code);
        }
    }
}
