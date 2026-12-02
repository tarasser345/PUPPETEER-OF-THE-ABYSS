using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Все тексты игры. Правится в одном месте, ключи стабильные.</summary>
    public static class LocalizationTable
    {
        public static readonly Dictionary<string, string> Ru = new Dictionary<string, string>
        {
            // --- Меню и общее ---
            { "ui.title", "КУКЛОВОДЫ БЕЗДНЫ" },
            { "ui.subtitle", "Акт I · Пыль и нити" },
            { "ui.play", "НАЧАТЬ" },
            { "ui.resume", "ПРОДОЛЖИТЬ" },
            { "ui.restart", "НАЧАТЬ ЗАНОВО" },
            { "ui.quit", "ВЫЙТИ" },
            { "ui.paused", "ПАУЗА" },
            { "ui.settings", "НАСТРОЙКИ" },
            { "ui.pause_hint", "W/S — выбор · E — подтвердить · A/D — изменить · Esc — назад" },
            { "ui.volume", "Громкость" },
            { "ui.fullscreen", "Режим окна" },
            { "ui.windowed", "в окне" },
            { "ui.fullscreen_on", "полный экран" },
            { "ui.back", "Назад" },
            { "ui.language", "Язык: RU" },
            { "ui.deaths", "Падений: {0}" },
            { "ui.controls", "A/D — идти · Space — прыжок · ЛКМ — удар · ПКМ — выстрел · F — сильный удар · Q — парирование · Shift — уклонение/подкат · R — лечение · S — присед · S+ЛКМ в воздухе — атака вниз" },
            { "ui.press_any", "Нажмите любую клавишу" },
            { "ui.hint_plate", "" },

            // --- Кат-сцены ---
            { "cutscene.usher.player", "Ты пришёл. Нити помнят твою маску, Бездушный." },
            { "cutscene.usher.line1", "Этот театр — мой. Я собрал его из пыли и забытья." },
            { "cutscene.usher.line2", "И ты не отнимешь его у меня — так же, как не отняли другие." },
            { "cutscene.usher.victory1", "…я снова чувствую руки. Это была не моя воля, друг." },
            { "cutscene.usher.victory2", "Ступай к стойке. У меня есть, чем тебя отблагодарить." },
            { "cutscene.richter.player", "Сцена помнит каждый шаг, Бездушный. Мои нити крепче твоих." },
            { "cutscene.richter.line1", "Ты сжёг мою партитуру. Я сыграю тебе похоронный марш." },
            { "cutscene.richter.line2", "Монокль — не трофей. Это последний глаз театра." },
            { "cutscene.richter.victory1", "…партитура оборвалась… Как тихо." },
            { "cutscene.richter.victory2", "Возьми монокль. Он — ключ к Цирку." },

            // --- Смерть ---
            { "death.title", "ЗАНАВЕС ОПУЩЕН" },
            { "death.hint", "Оркестр смолк. Куклу поднимут снова." },

            // --- Обучение ---
            { "tut.move", "A / D — идти вперёд и назад" },
            { "tut.jump", "SPACE — прыжок. Держите дольше, чтобы прыгнуть выше" },
            { "tut.wall", "Толкнитесь в стену и нажмите SPACE — отскок от стенки" },
            { "tut.combo", "J — лёгкий удар. Повторяйте в такт — выйдет серия из трёх" },
            { "tut.heavy", "K — сильный удар. Задержите клавишу, чтобы накопить силу" },
            { "tut.parry", "L — парирование. Мгновение до удара — и сталь отскочит" },
            { "tut.dodge", "SHIFT — уклонение. В рывке вас не достать" },
            { "tut.door", "E — открыть дверь на сцену" },
            { "tut.dummy", "Деревянный манекен не умирает. Тренируйтесь" },

            // --- Взаимодействия ---
            { "interact.lantern", "E — зажечь софит" },
            { "interact.rest", "Софит горит. Кукла собрана заново" },
            { "interact.door", "E — пройти дальше" },
            { "interact.locked", "Пока рано" },
            { "interact.talk", "E — поговорить с Кристианом" },
            { "interact.curtain", "E — срезать занавес" },
            { "interact.spotlight", "E — переключить софит" },

            // --- Попапы ---
            { "popup.parried", "ПАРИРОВАНО" },
            { "popup.riposte", "РАЗРЫВ НИТЕЙ" },
            { "popup.stagger", "СБИТ РИТМ" },
            { "popup.souls", "ДУШИ ВОЗВРАЩЕНЫ" },
            { "popup.boss_defeated", "НИТИ ОБРЕЗАНЫ" },
            { "popup.relic", "РЕЛИКВИЯ ПОЛУЧЕНА · РАЗБИТЫЙ МОНОКЛЬ" },
            { "popup.curtain_cut", "ЗАНАВЕС СРЕЗАН · ТАЙНИК НАЙДЕН" },

            // --- Магазин Кристиана ---
            { "shop.title", "КРИСТИАН · ТОРГОВЕЦ" },
            { "shop.greeting", "«Рад видеть тебя целым, мой безмолвный друг. Нити больше не тянут меня — теперь я сам по себе. Души при тебе? Тогда посмотрим, что можно улучшить.»" },
            { "shop.hint", "1–6 — купить   ·   E — закончить разговор" },
            { "shop.no_souls", "Душ не хватает" },
            { "shop.level", "ур." },
            { "shop.souls", "душ" },
            { "shop.souls_count", "Души: {0}" },
            { "shop.maxed", "макс." },
            { "upgrade.melee_damage", "Урон ближних атак" },
            { "upgrade.ranged_damage", "Урон дальних атак" },
            { "upgrade.ammo", "Боезапас" },
            { "upgrade.dodge", "Дальность уклонения" },
            { "upgrade.stamina", "Запас выносливости" },
            { "upgrade.heals", "Вместимость хилок" },

            // --- Уровни ---
            { "level.tutorial", "ЗА КУЛИСАМИ" },
            { "level.arena", "ПУСТАЯ СЦЕНА" },
            { "level.foyer", "ФОЙЕ" },
            { "level.foyer_restored", "ФОЙЕ · ПОСЛЕ БОЯ" },
            { "level.foyer_relic", "ФОЙЕ · РЕЛИКВИЯ" },
            { "level.opera", "ОПЕРНЫЙ ТЕАТР" },
            { "hint.talk_christian", "Кристиан ждёт у стойки регистрации" },
            { "hint.circus_next", "Разбитый монокль открывает путь в Цирк" },
            { "boss.usher", "АДМИНИСТРАТОР КРИСТИАН" },
            { "boss.richter", "РИХТЕР, ХРАНИТЕЛЬ ТЕАТРА" },

            // --- Финал ---
            { "end.title", "АНТРАКТ" },
            { "end.body", "Вы прошли демонстрационный акт.\nДальше — мастерская, кукловод и то, что двигает нитями." },
            { "end.back", "E — вернуться к началу" },
            { "end.any_key", "НАЖМИТЕ ЛЮБУЮ КЛАВИШУ" },

            // --- Прочее ---
            { "hud.hearts", "Сердца" },
            { "debug.on", "Debug ON" },
        };

        public static readonly Dictionary<string, string> En = new Dictionary<string, string>
        {
            { "ui.title", "PUPPETEERS OF THE ABYSS" },
            { "ui.subtitle", "Act I · Dust and Strings" },
            { "ui.play", "BEGIN" },
            { "ui.resume", "RESUME" },
            { "ui.restart", "START OVER" },
            { "ui.quit", "QUIT" },
            { "ui.paused", "PAUSED" },
            { "ui.settings", "SETTINGS" },
            { "ui.pause_hint", "W/S — select · E — confirm · A/D — change · Esc — back" },
            { "ui.volume", "Volume" },
            { "ui.fullscreen", "Window mode" },
            { "ui.windowed", "windowed" },
            { "ui.fullscreen_on", "fullscreen" },
            { "ui.back", "Back" },
            { "ui.language", "Language: EN" },
            { "ui.deaths", "Falls: {0}" },
            { "ui.controls", "A/D — move · Space — jump · LMB — strike · RMB — shot · F — heavy · Q — parry · Shift — dodge/slide · R — heal · S — crouch · S+LMB in air — plunge" },
            { "ui.press_any", "Press any key" },
            { "ui.hint_plate", "" },

            { "cutscene.usher.player", "You came. The strings remember your mask, Soulless." },
            { "cutscene.usher.line1", "This theatre is mine. I built it from dust and oblivion." },
            { "cutscene.usher.line2", "And you will not take it from me — as no one else could." },
            { "cutscene.usher.victory1", "...I can feel my hands again. That was not my will, friend." },
            { "cutscene.usher.victory2", "Go to the desk. I have something to thank you with." },
            { "cutscene.richter.player", "The stage remembers every step, Soulless. My strings are stronger." },
            { "cutscene.richter.line1", "You burned my score. I will play you a funeral march." },
            { "cutscene.richter.line2", "The monocle is no trophy. It is the theatre's last eye." },
            { "cutscene.richter.victory1", "...the score breaks off... How quiet." },
            { "cutscene.richter.victory2", "Take the monocle. It is the key to the Circus." },

            { "death.title", "THE CURTAIN FALLS" },
            { "death.hint", "The orchestra falls silent. The puppet will rise again." },

            { "tut.move", "A / D — walk" },
            { "tut.jump", "SPACE — jump. Hold longer to jump higher" },
            { "tut.wall", "Push into a wall and press SPACE — wall bounce" },
            { "tut.combo", "J — light strike. Keep the rhythm for a three-hit chain" },
            { "tut.heavy", "K — heavy strike. Hold the key to gather force" },
            { "tut.parry", "L — parry. A moment before the blow and steel will ring" },
            { "tut.dodge", "SHIFT — dodge. Nothing can reach you mid-roll" },
            { "tut.door", "E — open the door to the stage" },
            { "tut.dummy", "The wooden dummy will not die. Practise" },

            { "interact.lantern", "E — light the spotlight" },
            { "interact.rest", "The spotlight burns. The puppet is whole again" },
            { "interact.door", "E — go on" },
            { "interact.locked", "Not yet" },
            { "interact.talk", "E — talk to Christian" },
            { "interact.curtain", "E — cut the curtain" },
            { "interact.spotlight", "E — switch the spotlight" },

            { "popup.parried", "PARRIED" },
            { "popup.riposte", "STRINGS TORN" },
            { "popup.stagger", "OFF BEAT" },
            { "popup.souls", "SOULS RECOVERED" },
            { "popup.boss_defeated", "STRINGS CUT" },
            { "popup.relic", "RELIC ACQUIRED · CRACKED MONOCLE" },
            { "popup.curtain_cut", "CURTAIN CUT · CACHE FOUND" },

            { "shop.title", "CHRISTIAN · TRADER" },
            { "shop.greeting", "\"Good to see you whole, my silent friend. The strings no longer pull me — I am my own now. Got souls? Then let's see what we can improve.\"" },
            { "shop.hint", "1–6 — buy   ·   E — end the talk" },
            { "shop.no_souls", "Not enough souls" },
            { "shop.level", "lvl" },
            { "shop.souls", "souls" },
            { "shop.souls_count", "Souls: {0}" },
            { "shop.maxed", "max" },
            { "upgrade.melee_damage", "Melee damage" },
            { "upgrade.ranged_damage", "Ranged damage" },
            { "upgrade.ammo", "Ammo capacity" },
            { "upgrade.dodge", "Dodge distance" },
            { "upgrade.stamina", "Stamina pool" },
            { "upgrade.heals", "Heal capacity" },

            { "level.tutorial", "BEHIND THE CURTAIN" },
            { "level.arena", "THE EMPTY STAGE" },
            { "level.foyer", "THE FOYER" },
            { "level.foyer_restored", "THE FOYER · AFTER THE FIGHT" },
            { "level.foyer_relic", "THE FOYER · RELIC" },
            { "level.opera", "THE OPERA THEATRE" },
            { "hint.talk_christian", "Christian waits at the reception desk" },
            { "hint.circus_next", "The cracked monocle opens the way to the Circus" },
            { "boss.usher", "ADMINISTRATOR CHRISTIAN" },
            { "boss.richter", "RICHTER, KEEPER OF THE THEATRE" },

            { "end.title", "INTERMISSION" },
            { "end.body", "You survived the demonstration act.\nBeyond lie the workshop, the puppeteer, and whatever pulls the strings." },
            { "end.back", "E — back to the beginning" },
            { "end.any_key", "PRESS ANY KEY" },

            { "hud.hearts", "Hearts" },
            { "debug.on", "Debug ON" },
        };
    }
}
