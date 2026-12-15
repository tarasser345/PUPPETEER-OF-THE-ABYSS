using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// «Голос из зала»: пустой театр комментирует успехи, смерть и входы в локации.
    /// Реплики выходят через HUD-попап/субтитр и не мешают кат-сценам.
    /// </summary>
    public static class HallVoice
    {
        static int parryStreak;
        static float lastParryTime = -100f;
        static float lastPopupTime;
        static string lastVoiceKey;
        static readonly System.Random Rng = new System.Random(1729);
        static readonly System.Collections.Generic.HashSet<string> SaidLevels =
            new System.Collections.Generic.HashSet<string>();

        static readonly string[] ParryPool =
        {
            "voice.applause", "voice.parry1", "voice.parry2"
        };

        static readonly string[] DeathPool =
        {
            "voice.encore", "voice.death1", "voice.death2"
        };

        static readonly string[] PitPool =
        {
            "voice.pit1", "voice.pit2"
        };

        static readonly string[] BossWinPool =
        {
            "voice.boss_win1", "voice.boss_win2"
        };

        static readonly string[] IdlePool =
        {
            "voice.idle1", "voice.idle2"
        };

        /// <summary>Три парирования подряд — зал аплодирует.</summary>
        public static void OnParry()
        {
            float now = Time.unscaledTime;
            if (now - lastParryTime > 3f)
            {
                parryStreak = 0;
            }

            lastParryTime = now;
            parryStreak++;

            if (parryStreak >= 3)
            {
                parryStreak = 0;
                PoolPopup(ParryPool);
                // Phase 6: «Овация из темноты» — микро-бонус к перезарядке после трёх парирований подряд.
                if (Game.Player != null)
                {
                    Game.Player.GrantOvation(12f);
                }
            }
        }

        /// <summary>Смерть героя: в бою с боссом — его реплика, иначе голос зала.</summary>
        public static void OnDeath()
        {
            BossPuppet boss = BossPuppet.Active;
            if (boss != null && boss.IsAlive)
            {
                string prefix = BossPrefix(boss.BossId);
                if (FindKey("cutscene." + prefix + ".player_death"))
                {
                    ShowSubtitle("cutscene." + prefix + ".player_death", 2.6f);
                    return;
                }
            }

            PoolPopup(DeathPool);
        }

        /// <summary>Падение в оркестровую яму.</summary>
        public static void OnPit()
        {
            PoolPopup(PitPool);
        }

        /// <summary>Вход в локацию (после первого посещения).</summary>
        public static void OnLevelEnter(string levelId)
        {
            if (string.IsNullOrEmpty(levelId) || SaidLevels.Contains(levelId))
            {
                return;
            }

            string key = "voice.enter_" + levelId;
            if (!FindKey(key))
            {
                return;
            }

            SaidLevels.Add(levelId);
            ShowPopup(key);
        }

        /// <summary>Победа над боссом.</summary>
        public static void OnBossVictory(string bossId)
        {
            // У Тени и финального режиссёра свои сцены — голос зала не перебивает их.
            if (bossId == "boss.shadow" || bossId == "boss.director")
            {
                return;
            }

            PoolPopup(BossWinPool);
        }

        /// <summary>Долгое бездействие.</summary>
        public static void OnIdle()
        {
            PoolPopup(IdlePool);
        }

        /// <summary>Редкое событие «второй звонок» (после десятого поклона).</summary>
        public static void Bell()
        {
            ShowPopup("voice.bell");
        }

        static string BossPrefix(string bossId)
        {
            switch (bossId)
            {
                case "boss.richter":
                    return "richter";
                case "boss.bonnie":
                    return "bonnie";
                case "boss.shadow":
                    return "shadow";
                case "boss.puppeteer":
                    return "puppeteer";
                case "boss.black":
                    return "black";
                case "boss.director":
                    return "director";
                default:
                    return "usher";
            }
        }

        static void ShowPopup(string key)
        {
            if (Game.Hud == null || Time.unscaledTime - lastPopupTime < 2.5f)
            {
                return;
            }

            lastPopupTime = Time.unscaledTime;
            lastVoiceKey = key;
            Game.Hud.Popup(key);
        }

        static void ShowSubtitle(string key, float seconds)
        {
            if (Game.Hud == null || Time.unscaledTime - lastPopupTime < 2.5f)
            {
                return;
            }

            lastPopupTime = Time.unscaledTime;
            lastVoiceKey = key;
            Game.Hud.ShowSubtitle(key, seconds);
        }

        static void PoolPopup(string[] pool)
        {
            for (int attempt = 0; attempt < 4; attempt++)
            {
                string key = pool[Rng.Next(pool.Length)];
                if (pool.Length > 1 && key == lastVoiceKey)
                {
                    continue;
                }

                ShowPopup(key);
                return;
            }
        }

        static bool FindKey(string key)
        {
            // L.T возвращает сам ключ, если перевода нет; так отличаем наличие строки.
            return L.T(key) != key;
        }

        public static void Reset()
        {
            parryStreak = 0;
            lastParryTime = -100f;
            lastPopupTime = 0f;
            lastVoiceKey = null;
            SaidLevels.Clear();
        }
    }

    /// <summary>Драйвер голоса зала: раз в 40–45 секунд бездействия зал напоминает о себе.</summary>
    public class HallVoiceDriver : MonoBehaviour
    {
        float idleTimer;
        float lastMoveX;
        float lastPopTime;
        float rareTimer;
        int rareFlip;

        void Update()
        {
            if (TimeFx.Suspended || CutsceneDirector.IsPlaying || ShopUI.IsOpen || KrisMenu.IsOpen
                || LorePanel.IsOpen || (Game.Ctx != null && Game.Ctx.Pause != null && Game.Ctx.Pause.Paused)
                || Game.Ctx == null || Game.Ctx.Player == null)
            {
                idleTimer = 0f;
                return;
            }

            rareTimer += Time.unscaledDeltaTime;
            if (rareTimer > 105f)
            {
                rareTimer = 0f;
                rareFlip++;
                if (Game.Hud != null)
                {
                    if (rareFlip % 2 == 1)
                    {
                        Game.Hud.Popup("voice.eyes");
                    }
                    else
                    {
                        Game.Hud.Popup("popup.warm_seat");
                        Game.Hud.ShowSubtitle("voice.warm_seat", 2.6f);
                    }
                }
            }

            bool moved = Mathf.Abs(GameInput.MoveX) > 0.05f
                         || GameInput.JumpPressed || GameInput.LightPressed || GameInput.RangedPressed
                         || GameInput.DodgePressed || GameInput.InteractPressed;
            if (moved || Mathf.Abs(lastMoveX) > 0.05f)
            {
                idleTimer = 0f;
            }
            else
            {
                idleTimer += Time.unscaledDeltaTime;
            }

            lastMoveX = GameInput.MoveX;

            if (idleTimer > 42f && Time.unscaledTime - lastPopTime > 95f)
            {
                idleTimer = 0f;
                lastPopTime = Time.unscaledTime;
                HallVoice.OnIdle();
            }
        }
    }
}
