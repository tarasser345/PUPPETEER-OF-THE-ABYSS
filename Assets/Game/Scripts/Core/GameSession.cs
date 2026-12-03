using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Состояние забега, которое переживает перезагрузку уровня: сердца, чекпоинт, смерти.
    /// Здоровье — «сердца из стежков»: каждое сердце делится на PipsPerHeart сегментов.
    /// </summary>
    public static class GameSession
    {
        public const int PipsPerHeart = 4;

        public static int MaxHearts = 5;
        public static int Pips = MaxHearts * PipsPerHeart;
        public static int Deaths;

        public static string CurrentLevel = "tutorial";
        public static string RespawnLevel = "tutorial";
        public static Vector2 RespawnPos;
        public static bool HasCheckpoint;

        /// <summary>Души — валюта прокачки (ГДД). При смерти превращаются в сгусток на месте гибели.</summary>
        public static int Souls;

        /// <summary>Побеждён ли Администратор Кристиан (флаг прогресса).</summary>
        public static bool BossDefeated;

        /// <summary>Срезан ли интерактивный занавес в Фойе (флаг прогресса/секрета).</summary>
        public static bool CurtainCut;

        /// <summary>Побеждён ли Рихтер, Хранитель театра (Оперный театр).</summary>
        public static bool RichterDefeated;

        /// <summary>Получен ли разбитый монокль Рихтера (реликвия).</summary>
        public static bool RelicMonocle;

        /// <summary>Побеждён ли Омерзительный Бонни (Цирк), финальный босс акта I.</summary>
        public static bool BonnieDefeated;

        /// <summary>Получен ли «Билет в никуда» — реликвия Бонни.</summary>
        public static bool RelicTicket;

        /// <summary>Потрачено ли второе дыхание билета с последнего костра.</summary>
        public static bool TicketUsed;

        /// <summary>Пройдена ли комната испытаний в Фойе.</summary>
        public static bool TrialCleared;

        /// <summary>Сколько раз герой поклонился пустому залу.</summary>
        public static int Bows;

        /// <summary>Найдена ли секретная «Ложа №13» за занавесом.</summary>
        public static bool Box13Found;

        /// <summary>Найден ли секрет за занавесом в Оперном театре.</summary>
        public static bool OperaSecretFound;

        /// <summary>Найден ли секрет за занавесом в Цирке.</summary>
        public static bool CircusSecretFound;

        /// <summary>Срезанные занавесы по локациям (каждый занавес режется отдельно).</summary>
        public static readonly HashSet<string> CutCurtains = new HashSet<string>();

        /// <summary>Кристиан рассказал правду о Кукловоде (мини-сцена один раз за забег).</summary>
        public static bool PuppeteerRevealed;

        /// <summary>Начат ли Акт II «Кукольная мастерская».</summary>
        public static bool Act2Started;

        /// <summary>Побеждён ли Кукловод (финал Акта II).</summary>
        public static bool PuppeteerDefeated;

        /// <summary>Начат ли Акт III «Ледовый дворец».</summary>
        public static bool Act3Started;

        /// <summary>Побеждён ли Мистер Блэк в Ледовом дворце.</summary>
        public static bool BlackDefeated;

        /// <summary>Получены ли «Очки» — реликвия Мистера Блэка и ключ к Коридору Возвращения.</summary>
        public static bool RelicGlasses;

        /// <summary>Побеждён ли Кукловод в истинной форме (Кабинет, финал).</summary>
        public static bool DirectorDefeated;

        /// <summary>Просмотрена ли финальная сцена (карточки/титры/эпилог).</summary>
        public static bool FinaleSeen;

        /// <summary>Достигнута ли истинная концовка в текущем/последнем финале.</summary>
        public static bool TrueEnding;

        /// <summary>Прочитана ли «Книга зала» хотя бы раз (условие истинной концовки).</summary>
        public static bool BookRead;

        /// <summary>Последнее показанное приветствие Кристиана (одноразовые реплики).</summary>
        public static string LastGreeting = "";

        /// <summary>Открытые темы разговора (для пометки «новое»).</summary>
        public static readonly HashSet<string> SeenTalks = new HashSet<string>();

        /// <summary>Побеждена ли «Тень за софитами» (секрет при выключенном свете).</summary>
        public static bool ShadowDefeated;

        /// <summary>Локации, в которых герой уже был (для интро-карточек и голоса зала).</summary>
        public static readonly HashSet<string> VisitedLevels = new HashSet<string>();

        public static bool VisitLevel(string levelId)
        {
            if (string.IsNullOrEmpty(levelId))
            {
                return false;
            }

            return VisitedLevels.Add(levelId);
        }

        public static int MaxPips
        {
            get { return MaxHearts * PipsPerHeart; }
        }

        public static bool IsDead
        {
            get { return Pips <= 0; }
        }

        public static void ResetRun()
        {
            MaxHearts = 5;
            Pips = MaxPips;
            Deaths = 0;
            Souls = 0;
            BossDefeated = false;
            CurtainCut = false;
            RichterDefeated = false;
            RelicMonocle = false;
            BonnieDefeated = false;
            RelicTicket = false;
            TicketUsed = false;
            TrialCleared = false;
            Bows = 0;
            Box13Found = false;
            OperaSecretFound = false;
            CircusSecretFound = false;
            CutCurtains.Clear();
            PuppeteerRevealed = false;
            Act2Started = false;
            PuppeteerDefeated = false;
            Act3Started = false;
            BlackDefeated = false;
            RelicGlasses = false;
            DirectorDefeated = false;
            FinaleSeen = false;
            TrueEnding = false;
            BookRead = false;
            LastGreeting = "";
            SeenTalks.Clear();
            ShadowDefeated = false;
            VisitedLevels.Clear();
            Progression.Reset();
            CurrentLevel = "tutorial";
            RespawnLevel = "tutorial";
            HasCheckpoint = false;
            RespawnPos = Vector2.zero;
        }

        public static void AddSouls(int amount)
        {
            Souls = Mathf.Max(0, Souls + amount);
        }

        public static void HealFull()
        {
            Pips = MaxPips;
        }

        public static void HealPips(int amount)
        {
            Pips = Mathf.Clamp(Pips + amount, 0, MaxPips);
        }

        /// <summary>Наносит урон в стежках. Возвращает true, если кукла «рассыпалась».</summary>
        public static bool Damage(int pips)
        {
            if (pips <= 0)
            {
                return IsDead;
            }

            Pips = Mathf.Max(0, Pips - pips);
            return Pips <= 0;
        }

        public static void SetCheckpoint(string levelId, Vector2 position)
        {
            RespawnLevel = levelId;
            RespawnPos = position;
            HasCheckpoint = true;
            TicketUsed = false;
        }

        public static void RegisterDeath()
        {
            Deaths++;
            Pips = MaxPips;
        }

        /// <summary>
        /// Условие истинной концовки: все боссы (включая секретного), все секреты,
        /// испытание, «Книга зала» и раскрытый твист Кукловода. Победа над boss.director
        /// сама запускает финал, поэтому в условие не входит.
        /// </summary>
        public static bool IsTrueEndingEligible()
        {
            return BossDefeated && RichterDefeated && BonnieDefeated && PuppeteerDefeated
                   && BlackDefeated
                   && RelicMonocle && RelicTicket && RelicGlasses
                   && Box13Found && OperaSecretFound && CircusSecretFound
                   && TrialCleared
                   && ShadowDefeated
                   && PuppeteerRevealed
                   && BookRead;
        }

        /// <summary>Все ли боссы основной линии повержены (без финальной «истинной формы»).</summary>
        public static bool AllBossesDefeated
        {
            get
            {
                return BossDefeated && RichterDefeated && BonnieDefeated
                       && PuppeteerDefeated && BlackDefeated;
            }
        }

        /// <summary>Найдено ли секретов театра: Ложа №13, Опера, Цирк, Тень (0..4).</summary>
        public static int SecretCount
        {
            get
            {
                int count = 0;
                if (Box13Found)
                {
                    count++;
                }

                if (OperaSecretFound)
                {
                    count++;
                }

                if (CircusSecretFound)
                {
                    count++;
                }

                if (ShadowDefeated)
                {
                    count++;
                }

                return count;
            }
        }

        /// <summary>Короткий отчёт об условиях истинной концовки (отладка/смоук).</summary>
        public static string TrueEndingReport()
        {
            return "bosses=" + (AllBossesDefeated ? 1 : 0)
                   + " trial=" + (TrialCleared ? 1 : 0)
                   + " shadow=" + (ShadowDefeated ? 1 : 0)
                   + " secrets=" + SecretCount + "/4"
                   + " book=" + (BookRead ? 1 : 0)
                   + " twist=" + (PuppeteerRevealed ? 1 : 0)
                   + " eligible=" + (IsTrueEndingEligible() ? 1 : 0);
        }
    }
}
