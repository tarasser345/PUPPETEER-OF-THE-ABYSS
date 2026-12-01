using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Puppeteers
{
    /// <summary>
    /// Точка входа: собирает подсистемы, загружает уровень из ASCII и управляет переходами/смертью.
    /// Сцена содержит только этот объект — весь мир создаётся кодом.
    /// </summary>
    [DefaultExecutionOrder(-100)]
    public class GameBootstrap : MonoBehaviour
    {
        [Tooltip("Пусто = определить по имени сцены (arena/tutorial)")]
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

                LoadLevelInternal(startId, new Vector2(save.checkpointX, save.checkpointY));
            }
            else
            {
                LoadLevelInternal(startId, null);
            }

            StartCoroutine(FadeInRoutine(1.1f));

            // Режим съёмки кадров для презентации (только с аргументом -shots).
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

        // ------------------------------------------------------------------ Уровни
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
                // Не оставляем игрока с чёрным экраном: пишем понятную ошибку и продолжаем.
                Debug.LogError("[Puppeteers] Не удалось собрать уровень '" + def.Id + "': " + e);
                if (ctx.Fade != null)
                {
                    ctx.Fade.SetAlpha(0f);
                }
            }

            if (ctx.Hud != null)
            {
                ctx.Hud.HideDeath();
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

            LoadLevelInternal(id, null);
            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.7f);
            transitioning = false;
        }

        /// <summary>Финал акта: карточка «Антракт», затем возврат в начало (демо-цикл).</summary>
        IEnumerator ActEndRoutine()
        {
            GameSession.BossDefeated = true;
            SaveManager.Save();

            // Кат-сцена уже вывела игрока в чёрный экран: показываем карточку поверх.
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

            SaveManager.Clear();
            GameSession.ResetRun();
            LoadLevelInternal("tutorial", null);
            yield return new WaitForSecondsRealtime(0.2f);
            yield return ctx.Fade.FadeIn(0.8f);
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

        // ------------------------------------------------------------------ Смерть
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

        // ------------------------------------------------------------------ Фолбэк
        /// <summary>Если открыть пустую сцену и нажать Play — мир соберётся сам.</summary>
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
