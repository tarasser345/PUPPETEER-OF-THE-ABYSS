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
            { "ui.language", "Язык: RU" },
            { "ui.deaths", "Падений: {0}" },
            { "ui.controls", "A/D — идти   ·   Space — прыжок   ·   ЛКМ — удар   ·   ПКМ — выстрел   ·   F — сильный удар   ·   Q — парирование   ·   Shift — уклонение   ·   R — лечение" },
            { "ui.press_any", "Нажмите любую клавишу" },
            { "ui.hint_plate", "" },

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

            // --- Попапы ---
            { "popup.parried", "ПАРИРОВАНО" },
            { "popup.riposte", "РАЗРЫВ НИТЕЙ" },
            { "popup.stagger", "СБИТ РИТМ" },
            { "popup.souls", "ДУШИ ВОЗВРАЩЕНЫ" },
            { "popup.boss_defeated", "НИТИ ОБРЕЗАНЫ" },

            // --- Уровни ---
            { "level.tutorial", "ЗА КУЛИСАМИ" },
            { "level.arena", "ПУСТАЯ СЦЕНА" },
            { "level.foyer", "ФОЙЕ" },
            { "boss.usher", "АДМИНИСТРАТОР КРИСТИАН" },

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
            { "ui.language", "Language: EN" },
            { "ui.deaths", "Falls: {0}" },
            { "ui.controls", "A/D — move   ·   Space — jump   ·   LMB — strike   ·   RMB — shot   ·   F — heavy   ·   Q — parry   ·   Shift — dodge   ·   R — heal" },
            { "ui.press_any", "Press any key" },
            { "ui.hint_plate", "" },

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

            { "popup.parried", "PARRIED" },
            { "popup.riposte", "STRINGS TORN" },
            { "popup.stagger", "OFF BEAT" },
            { "popup.souls", "SOULS RECOVERED" },
            { "popup.boss_defeated", "STRINGS CUT" },

            { "level.tutorial", "BEHIND THE CURTAIN" },
            { "level.arena", "THE EMPTY STAGE" },
            { "level.foyer", "THE FOYER" },
            { "boss.usher", "ADMINISTRATOR CHRISTIAN" },

            { "end.title", "INTERMISSION" },
            { "end.body", "You survived the demonstration act.\nBeyond lie the workshop, the puppeteer, and whatever pulls the strings." },
            { "end.back", "E — back to the beginning" },
            { "end.any_key", "PRESS ANY KEY" },

            { "hud.hearts", "Hearts" },
            { "debug.on", "Debug ON" },
        };
    }
}
