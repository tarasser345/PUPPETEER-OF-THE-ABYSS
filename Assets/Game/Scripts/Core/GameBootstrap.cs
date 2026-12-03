using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Puppeteers
{
    /// <summary>
    /// РўРѕС‡РєР° РІС…РѕРґР°: СЃРѕР±РёСЂР°РµС‚ РїРѕРґСЃРёСЃС‚РµРјС‹, Р·Р°РіСЂСѓР¶Р°РµС‚ СѓСЂРѕРІРµРЅСЊ РёР· ASCII Рё СѓРїСЂР°РІР»СЏРµС‚ РїРµСЂРµС…РѕРґР°РјРё/СЃРјРµСЂС‚СЊСЋ.
    /// РЎС†РµРЅР° СЃРѕРґРµСЂР¶РёС‚ С‚РѕР»СЊРєРѕ СЌС‚РѕС‚ РѕР±СЉРµРєС‚ вЂ” РІРµСЃСЊ РјРёСЂ СЃРѕР·РґР°С‘С‚СЃСЏ РєРѕРґРѕРј.
    /// </summary>
    [DefaultExecutionOrder(-100)]
    public class GameBootstrap : MonoBehaviour
    {
        [Tooltip("РџСѓСЃС‚Рѕ = РѕРїСЂРµРґРµР»РёС‚СЊ РїРѕ РёРјРµРЅРё СЃС†РµРЅС‹ (arena/tutorial)")]
        public string levelId = "";

        public static GameBootstrap Instance { get; private set; }

        static bool booted;

        GameContext ctx;
        bool transitioning;

        void Awake()
        {
            if (booted && Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            booted = true;
            Instance = this;

            Application.targetFrameRate = 60;
            QualitySettings.vSyncCount = 1;
            Time.fixedDeltaTime = 1f / 60f;
            Physics2D.queriesStartInColliders = false;
            Physics2D.queriesHitTriggers = false;
            UnityEngine.Random.InitState(1337);

            Layers.ConfigureCollisionMatrix();
            L.Init();

            BuildServices();
            GameSession.ResetRun();

            string startId = string.IsNullOrEmpty(levelId)
                ? LevelCatalog.GuessFromScene(SceneManager.GetActiveScene().name)
                : levelId;

            SaveData save = SaveManager.Load();
            if (save != null && save.hasCheckpoint)
            {
                SaveManager.Apply(save);
                if (!string.IsNullOrEmpty(save.checkpointLevel))
                {
                    startId = save.checkpointLevel;
                }

                Vector2? spawn = new Vector2(save.checkpointX, save.checkpointY);

                // Акт II уже завершён, а чекпоинт остался в мастерской: продолжаем со дворца,
                // чтобы не проходить мастерскую заново (акт III сюжетно уже начался).
                if (save.act3Started && save.puppeteerDefeated && !save.finaleSeen
                    && startId == "workshop")
                {
                    startId = "ice";
                    spawn = null;
                }

                LoadLevelInternal(startId, spawn);
            }
            else
            {
                LoadLevelInternal(startId, null);
            }

            StartCoroutine(FadeInRoutine(1.1f));

            // Р РµР¶РёРј СЃСЉС‘РјРєРё РєР°РґСЂРѕРІ РґР»СЏ РїСЂРµР·РµРЅС‚Р°С†РёРё (С‚РѕР»СЊРєРѕ СЃ Р°СЂРіСѓРјРµРЅС‚РѕРј -shots).
            AutoShots.ParseCommandLine();
            if (AutoShots.Requested)
            {
                gameObject.AddComponent<AutoShots>();
            }
        }

        void OnDestroy()
        {
            if (Instance == this)
            {
                Instance = null;
                booted = false;
            }
        }

        void BuildServices()
        {
            ctx = new GameContext();
            ctx.Boot = this;
            Game.Ctx = ctx;

            var timeGo = new GameObject("~Time");
            ctx.Time = timeGo.AddComponent<TimeFx>();

            var fadeGo = new GameObject("~Fade");
            ctx.Fade = fadeGo.AddComponent<ScreenFade>();

            ctx.Audio = GameAudio.Create();
            ctx.Camera = CameraRig.Create();
            ctx.Lighting = LightingRig.Create();
            ctx.Hud = Hud.Create(ctx.Camera.Camera);
            ctx.Pause = PauseMenu.Create();
            CutsceneDirector.Create();
            var hallVoice = new GameObject("~HallVoice");
            hallVoice.AddComponent<HallVoiceDriver>();

            ctx.World = new GameObject("World").transform;
        }

        void Update()
        {
            GameInput.Poll();

            if (GameInput.RestartPressed)
            {
                RestartRun();
            }
        }

        // ------------------------------------------------------------------ РЈСЂРѕРІРЅРё
        void LoadLevelInternal(string id, Vector2? spawn)
        {
            LevelDef def = LevelCatalog.Get(id);
            ctx.Def = def;
            GameSession.CurrentLevel = def.Id;

            if (ctx.Level != null && ctx.Level.Root != null)
            {
                Destroy(ctx.Level.Root.gameObject);
            }

            if (ctx.Player != null)
            {
                Destroy(ctx.Player.gameObject);
            }

            if (ctx.World == null)
            {
                ctx.World = new GameObject("World").transform;
            }

            ctx.Camera.SetSize(def.CameraSize);

            if (ctx.Lighting != null)
            {
                ctx.Lighting.ApplyLevelMood(def.Id);
            }

            try
            {
                ctx.Level = LevelBuilder.Build(ctx);

                Vector2 position;
                if (spawn.HasValue)
                {
                    position = spawn.Value;
                }
                else if (GameSession.HasCheckpoint && GameSession.RespawnLevel == def.Id)
                {
                    position = GameSession.RespawnPos;
                }
                else
                {
                    position = ctx.Level.PlayerSpawn;
                }

                ctx.Player = PlayerController.Spawn(position);
                ctx.Camera.Target = ctx.Player.transform;
                ctx.Camera.SetBounds(ctx.Level.Bounds);
                ctx.Camera.SnapToTarget();
            }
            catch (System.Exception e)
            {
                // РќРµ РѕСЃС‚Р°РІР»СЏРµРј РёРіСЂРѕРєР° СЃ С‡С‘СЂРЅС‹Рј СЌРєСЂР°РЅРѕРј: РїРёС€РµРј РїРѕРЅСЏС‚РЅСѓСЋ РѕС€РёР±РєСѓ Рё РїСЂРѕРґРѕР»Р¶Р°РµРј.
                Debug.LogError("[Puppeteers] РќРµ СѓРґР°Р»РѕСЃСЊ СЃРѕР±СЂР°С‚СЊ СѓСЂРѕРІРµРЅСЊ '" + def.Id + "': " + e);
                if (ctx.Fade != null)
                {
                    ctx.Fade.SetAlpha(0f);
                }
            }

            if (ctx.Hud != null)
            {
                ctx.Hud.HideDeath();
                ctx.Hud.HideBossBar();
                ctx.Hud.SetHint(null);
                ctx.Hud.SetPrompt(null);
                ctx.Hud.ShowTitle(def.NameKey);
            }

            if (ctx.Audio != null)
            {
                GameAudio.SetAmbience(def.Background == "hall" ? 0.2f : 0.14f);
            }
        }

        public static void GoToLevel(string id)
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.TransitionRoutine(id));
        }

        public static void RestartRun()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.RestartRoutine());
        }

        IEnumerator TransitionRoutine(string id)
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;

            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            yield return ctx.Fade.FadeOut(0.45f);

            if (string.IsNullOrEmpty(id) || id == "end")
            {
                yield return ActEndRoutine();
                transitioning = false;
                yield break;
            }

            if (id == "end2")
            {
                yield return Act2EndRoutine();
                transitioning = false;
                yield break;
            }

            if (id == "end3")
            {
                // Отладочная точка входа в финальную сцену (смоук/шоты): играет финал
                // напрямую, без боя с boss.director. В обычном прохождении не используется.
                // Экран уже затемнён переходом — снимаем флаг, иначе FinaleEndRoutine выйдет.
                transitioning = false;
                yield return FinaleEndRoutine();
                yield break;
            }

            LoadLevelInternal(id, null);
            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.7f);
            transitioning = false;
        }

        /// <summary>Р¤РёРЅР°Р» Р°РєС‚Р°: РєР°СЂС‚РѕС‡РєР° В«РђРЅС‚СЂР°РєС‚В», Р·Р°С‚РµРј РІРѕР·РІСЂР°С‚ РІ РЅР°С‡Р°Р»Рѕ (РґРµРјРѕ-С†РёРєР»).</summary>
        IEnumerator ActEndRoutine()
        {
            GameSession.BossDefeated = true;
            SaveManager.Save();

            // РљР°С‚-СЃС†РµРЅР° СѓР¶Рµ РІС‹РІРµР»Р° РёРіСЂРѕРєР° РІ С‡С‘СЂРЅС‹Р№ СЌРєСЂР°РЅ: РїРѕРєР°Р·С‹РІР°РµРј РєР°СЂС‚РѕС‡РєСѓ РїРѕРІРµСЂС….
            if (ctx.Fade != null)
            {
                ctx.Fade.SetAlpha(0f);
            }

            TimeFx.Suspended = true;

            if (CutsceneDirector.Instance != null)
            {
                yield return CutsceneDirector.Instance.PlayEndCard();
            }
            else
            {
                yield return new WaitForSecondsRealtime(2.5f);
            }

            TimeFx.Suspended = false;
            yield return ctx.Fade.FadeOut(0.45f);

            // Акт I завершён — открываем Акт II «Кукольная мастерская».
            GameSession.Act2Started = true;
            SaveManager.Save();
            LoadLevelInternal("workshop", null);
            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
        }

        /// <summary>
        /// Финал Акта II: карточка «Занавес» и переход в Акт III «Ледовый дворец».
        /// Демо-цикл здесь больше не сбрасывается — это делает только финал игры.
        /// </summary>
        IEnumerator Act2EndRoutine()
        {
            if (ctx.Fade != null)
            {
                ctx.Fade.SetAlpha(0f);
            }

            TimeFx.Suspended = true;
            if (CutsceneDirector.Instance != null)
            {
                yield return CutsceneDirector.Instance.PlayAct2EndCard();
            }
            else
            {
                yield return new WaitForSecondsRealtime(2.5f);
            }

            TimeFx.Suspended = false;
            yield return ctx.Fade.FadeOut(0.45f);

            // Акт II завершён, сезон объявлен: открываем Акт III «Ледовый дворец».
            GameSession.Act3Started = true;
            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            LoadLevelInternal("ice", null);
            if (ctx.Player != null)
            {
                // Начало Акта III — контрольная точка: после перезапуска игра вернётся во дворец.
                GameSession.SetCheckpoint("ice", ctx.Player.transform.position);
            }

            SaveManager.Save();
            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
        }

        /// <summary>Победа над Кукловодом — финал Акта II.</summary>
        public static void OnPuppeteerDefeated()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.PuppeteerEndRoutine());
        }

        IEnumerator PuppeteerEndRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;
            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            GameSession.PuppeteerDefeated = true;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.7f);
            yield return Act2EndRoutine();
            transitioning = false;
        }

        // ------------------------------------------------------------------ Акт III и финал
        /// <summary>Победа над Мистером Блэком: реликвия «Очки» и открытая дверь в Коридор Возвращения.</summary>
        public static void OnBlackDefeated()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.AfterBlackRoutine());
        }

        IEnumerator AfterBlackRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;
            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            // Флаги уже выставлены в BossPuppet.Die; дублируем идемпотентно для надёжности.
            GameSession.BlackDefeated = true;
            GameSession.RelicGlasses = true;
            SaveManager.Save();

            if (ctx.Hud != null)
            {
                ctx.Hud.ShowTitle("level.ice_cleared");
                ctx.Hud.Popup("popup.relic_glasses");
                ctx.Hud.SetHint(L.T("hint.glasses_door"));
                ctx.Hud.SetSouls(GameSession.Souls);
            }

            if (Game.Player != null)
            {
                Vfx.Glow((Vector2)Game.Player.transform.position + new Vector2(0f, 1.4f), 4f,
                    Palette.Amber, 0.8f);
            }

            // Уровень не перезагружаем: дверь D в конце зала теперь открыта, игрок идёт сам
            // (ice -> corridor по двери).
            yield return new WaitForSecondsRealtime(0.3f);
            transitioning = false;
        }

        /// <summary>Победа над Истинной формой Кукловода — финальная сцена, концовка и возврат в демо.</summary>
        public static void OnDirectorDefeated()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.FinaleEndRoutine());
        }

        IEnumerator FinaleEndRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;
            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            GameSession.DirectorDefeated = true;
            // Условие истинной концовки проверяем ДО сброса забега.
            bool trueEnding = GameSession.IsTrueEndingEligible();
            GameSession.TrueEnding = trueEnding;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.8f);
            if (ctx.Fade != null)
            {
                ctx.Fade.SetAlpha(0f);
            }

            TimeFx.Suspended = true;
            if (CutsceneDirector.Instance != null)
            {
                yield return CutsceneDirector.Instance.PlayFinale(trueEnding);
            }
            else
            {
                yield return new WaitForSecondsRealtime(3f);
            }

            TimeFx.Suspended = false;
            GameSession.FinaleSeen = true;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.5f);

            // Титры закончились: аккуратный сброс забега и возврат в демо-цикл (tutorial).
            GameSession.ResetRun();
            // Метка финала остаётся в памяти сессии (и в сейве без чекпоинта — как отметка).
            GameSession.FinaleSeen = true;
            GameSession.TrueEnding = trueEnding;
            SaveManager.Save();
            LoadLevelInternal("tutorial", null);
            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
            transitioning = false;
        }

        /// <summary>РџРѕСЃР»Рµ РїРѕР±РµРґС‹ РЅР°Рґ Р±РѕСЃСЃРѕРј РІРѕР·РІСЂР°С‰Р°РµРјСЃСЏ РІ Р¤РѕР№Рµ: РљСЂРёСЃС‚РёР°РЅ С‚РµРїРµСЂСЊ РґСЂСѓРі Рё С‚РѕСЂРіРѕРІРµС†.</summary>
        public static void OnBossDefeated()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.AfterBossRoutine());
        }

        IEnumerator AfterBossRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;

            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            GameSession.BossDefeated = true;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.7f);

            LoadLevelInternal("foyer", new Vector2(6f, 4.1f));

            if (ctx.Hud != null)
            {
                ctx.Hud.ShowTitle("level.foyer_restored");
                ctx.Hud.SetHint(L.T("hint.talk_christian"));
            }

            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
            transitioning = false;
        }

        /// <summary>После победы над Рихтером: реликвия-монокль и возврат в Фойе-хаб.</summary>
        public static void OnRichterDefeated()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.AfterRichterRoutine());
        }

        IEnumerator AfterRichterRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;

            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            GameSession.RichterDefeated = true;
            GameSession.RelicMonocle = true;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.7f);

            LoadLevelInternal("foyer", new Vector2(6f, 4.1f));

            if (ctx.Hud != null)
            {
                ctx.Hud.ShowTitle("level.foyer_relic");
                ctx.Hud.Popup("popup.relic");
                ctx.Hud.SetHint(L.T("hint.circus_next"));
                ctx.Hud.SetSouls(GameSession.Souls);
            }

            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
            transitioning = false;
        }

        /// <summary>Финальная победа акта I: Бонни повержен, «Билет в никуда» получен, финальная дверь открыта.</summary>
        public static void OnBonnieDefeated()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.AfterBonnieRoutine());
        }

        IEnumerator AfterBonnieRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;

            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            GameSession.BonnieDefeated = true;
            GameSession.RelicTicket = true;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.7f);

            LoadLevelInternal("foyer", new Vector2(6f, 4.1f));

            if (ctx.Hud != null)
            {
                ctx.Hud.ShowTitle("level.foyer_finale");
                ctx.Hud.Popup("popup.relic_ticket");
                ctx.Hud.SetHint(L.T("hint.final_door"));
                ctx.Hud.SetSouls(GameSession.Souls);
            }

            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
            transitioning = false;
        }

        /// <summary>Комната испытаний пройдена: возврат в Фойе-хаб и награда.</summary>
        public static void OnTrialCleared()
        {
            if (Instance == null)
            {
                return;
            }

            Instance.StartCoroutine(Instance.AfterTrialRoutine());
        }

        IEnumerator AfterTrialRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;

            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            GameSession.TrialCleared = true;
            SaveManager.Save();

            yield return ctx.Fade.FadeOut(0.6f);

            LoadLevelInternal("foyer", new Vector2(6f, 4.1f));

            if (ctx.Hud != null)
            {
                ctx.Hud.ShowTitle("level.foyer_trial");
                ctx.Hud.Popup("popup.trial_clear");
                ctx.Hud.SetHint(L.T("hint.trial_done"));
                ctx.Hud.SetSouls(GameSession.Souls);
            }

            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
            transitioning = false;
        }

        IEnumerator RestartRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            transitioning = true;
            if (ctx.Pause != null)
            {
                ctx.Pause.SetPaused(false);
            }

            yield return ctx.Fade.FadeOut(0.4f);
            SaveManager.Clear();
            GameSession.ResetRun();
            LoadLevelInternal("tutorial", null);
            yield return new WaitForSecondsRealtime(0.1f);
            yield return ctx.Fade.FadeIn(0.7f);
            transitioning = false;
        }

        IEnumerator FadeInRoutine(float duration)
        {
            if (ctx.Fade == null)
            {
                yield break;
            }

            ctx.Fade.SetAlpha(1f);
            yield return ctx.Fade.FadeIn(duration);
        }

        // ------------------------------------------------------------------ РЎРјРµСЂС‚СЊ
        public void OnPlayerDied()
        {
            StartCoroutine(DeathRoutine());
        }

        IEnumerator DeathRoutine()
        {
            if (transitioning)
            {
                yield break;
            }

            yield return new WaitForSecondsRealtime(2.9f);
            yield return ctx.Fade.FadeOut(0.9f);

            GameSession.RegisterDeath();

            string level = GameSession.HasCheckpoint ? GameSession.RespawnLevel : GameSession.CurrentLevel;
            Vector2? spawn = GameSession.HasCheckpoint ? (Vector2?)GameSession.RespawnPos : null;
            LoadLevelInternal(level, spawn);

            yield return new WaitForSecondsRealtime(0.25f);
            yield return ctx.Fade.FadeIn(0.9f);
        }

        // ------------------------------------------------------------------ Р¤РѕР»Р±СЌРє
        /// <summary>Р•СЃР»Рё РѕС‚РєСЂС‹С‚СЊ РїСѓСЃС‚СѓСЋ СЃС†РµРЅСѓ Рё РЅР°Р¶Р°С‚СЊ Play вЂ” РјРёСЂ СЃРѕР±РµСЂС‘С‚СЃСЏ СЃР°Рј.</summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoBoot()
        {
            if (Instance != null)
            {
                return;
            }

            var go = new GameObject("GameBootstrap (auto)");
            go.AddComponent<GameBootstrap>();
        }
    }
}

