using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Комната испытаний (ГДД): три волны врагов на арене, после зачистки — награда душами
    /// и возврат в Фойе-хаб. Создаётся из символа 'W' в ASCII-карте уровня trial.
    /// </summary>
    public class TrialArena : MonoBehaviour
    {
        public const int TotalWaves = 3;
        public const int RewardSouls = 150;

        LevelRuntime rt;
        Vector2 origin;
        readonly List<IEnemy> alive = new List<IEnemy>();
        int wave;
        float timer = 1.4f;
        bool started;
        bool finished;

        public static TrialArena Create(Transform parent, Vector2 floor, LevelRuntime rt)
        {
            var go = new GameObject("TrialArena");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);

            var arena = go.AddComponent<TrialArena>();
            arena.rt = rt;
            arena.origin = floor;
            return arena;
        }

        void Update()
        {
            if (finished)
            {
                return;
            }

            if (!started)
            {
                timer -= Time.deltaTime;
                if (timer <= 0f)
                {
                    started = true;
                    StartWave();
                }

                return;
            }

            for (int i = alive.Count - 1; i >= 0; i--)
            {
                if (alive[i] == null || !alive[i].IsAlive)
                {
                    alive.RemoveAt(i);
                }
            }

            if (alive.Count > 0)
            {
                return;
            }

            timer -= Time.deltaTime;
            if (timer > 0f)
            {
                return;
            }

            if (wave >= TotalWaves)
            {
                FinishTrial();
            }
            else
            {
                StartWave();
            }
        }

        void StartWave()
        {
            wave++;
            timer = 2.2f;
            alive.Clear();

            if (Game.Hud != null)
            {
                Game.Hud.SetHint(string.Format(L.T("trial.wave"), wave, TotalWaves));
            }

            if (wave == 1)
            {
                Spawn(EnemyKind.Grunt, -6f);
                Spawn(EnemyKind.Grunt, 6f);
            }
            else if (wave == 2)
            {
                Spawn(EnemyKind.Grunt, -7f);
                Spawn(EnemyKind.Executioner, 7f);
            }
            else
            {
                Spawn(EnemyKind.Executioner, -6f);
                Spawn(EnemyKind.Executioner, 6f);
            }
        }

        void Spawn(EnemyKind kind, float dx)
        {
            var feet = new Vector2(origin.x + dx, origin.y + 0.05f);
            PuppetEnemy enemy = EnemyFactory.Spawn(kind, transform, feet, rt);
            rt.AddEnemy(enemy);
            alive.Add(enemy);
        }

        void FinishTrial()
        {
            finished = true;
            GameSession.TrialCleared = true;
            GameSession.AddSouls(RewardSouls);
            SaveManager.Save();

            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.trial_clear");
                Game.Hud.SetHint(null);
                Game.Hud.SetSouls(GameSession.Souls);
            }

            GameBootstrap.OnTrialCleared();
        }
    }
}
