// Исполняемые самотесты чистой логики (без Unity): парсер уровней, сердца, локализация, HitInfo.
// Запуск: dotnet run --project Tools/CompileCheck
using System;
using System.IO;
using Puppeteers;

namespace Puppeteers.Tests
{
    public static class SelfTest
    {
        static int checks;
        static int failures;

        public static int Main(string[] args)
        {
            string root = FindRoot();
            Console.WriteLine("[selftest] project root: " + root);

            TestLevels(root);
            TestHearts();
            TestHitInfo();
            TestLocalization();
            TestCoordinates();
            TestDesignInvariants();

            Console.WriteLine("[selftest] checks=" + checks + " failures=" + failures);
            return failures == 0 ? 0 : 1;
        }

        static string FindRoot()
        {
            string dir = Directory.GetCurrentDirectory();
            for (int i = 0; i < 8 && !string.IsNullOrEmpty(dir); i++)
            {
                if (Directory.Exists(Path.Combine(dir, "Assets")) && Directory.Exists(Path.Combine(dir, "ProjectSettings")))
                {
                    return dir;
                }

                dir = Path.GetDirectoryName(dir);
            }

            return Directory.GetCurrentDirectory();
        }

        // ------------------------------------------------------------------ Уровни
        static void TestLevels(string root)
        {
            string dir = Path.Combine(root, "Assets", "Game", "Resources", "Levels");
            CheckLevel(dir, "tutorial", 108, 20, "arena");
            CheckLevel(dir, "arena", 84, 22, "end");

            LevelDef empty = LevelCatalog.ParseText("", "x");
            Check(empty == null, "empty text -> null level");

            LevelDef noSeparator = LevelCatalog.ParseText("id: broken\nP..\n###", "broken");
            Check(noSeparator == null, "missing '---' -> null level");
        }

        static void CheckLevel(string dir, string id, int width, int height, string next)
        {
            string path = Path.Combine(dir, id + ".txt");
            Check(File.Exists(path), id + ": file exists");
            if (!File.Exists(path))
            {
                return;
            }

            LevelDef def = LevelCatalog.ParseText(File.ReadAllText(path), id);
            Check(def != null, id + ": parsed");
            if (def == null)
            {
                return;
            }

            Check(def.Id == id, id + ": id");
            Check(def.Width == width, id + ": width=" + def.Width + " (expected " + width + ")");
            Check(def.Height == height, id + ": height=" + def.Height + " (expected " + height + ")");
            Check(def.NextLevel == next, id + ": next='" + def.NextLevel + "'");
            Check(def.CameraSize > 3f, id + ": camera size");

            bool widthsOk = true;
            for (int i = 0; i < def.Rows.Length; i++)
            {
                if (def.Rows[i].Length != def.Width)
                {
                    widthsOk = false;
                }
            }

            Check(widthsOk, id + ": every row padded to width");

            bool hasSpawn = false;
            bool hasDoor = false;
            int solids = 0;
            for (int y = 0; y < def.Height; y++)
            {
                string row = def.Rows[y];
                for (int x = 0; x < row.Length; x++)
                {
                    char c = row[x];
                    if (c == 'P') hasSpawn = true;
                    if (c == 'D') hasDoor = true;
                    if (c == '#') solids++;
                }
            }

            Check(hasSpawn, id + ": player spawn 'P'");
            Check(hasDoor, id + ": exit door 'D'");
            Check(solids > 100, id + ": solid tiles=" + solids);
        }

        // ------------------------------------------------------------------ Сердца
        static void TestHearts()
        {
            GameSession.ResetRun();
            Check(GameSession.MaxHearts == 5, "hearts: max=5");
            Check(GameSession.PipsPerHeart == 4, "hearts: 4 pips per heart");
            Check(GameSession.Pips == 20, "hearts: full=20");
            Check(!GameSession.IsDead, "hearts: alive at start");

            GameSession.Damage(3);
            Check(GameSession.Pips == 17, "hearts: 20-3=17");
            Check(!GameSession.IsDead, "hearts: alive at 17");

            GameSession.Damage(100);
            Check(GameSession.Pips == 0, "hearts: clamp at 0");
            Check(GameSession.IsDead, "hearts: dead at 0");

            GameSession.RegisterDeath();
            Check(GameSession.Deaths == 1, "hearts: death counter");
            Check(GameSession.Pips == 20, "hearts: refill on death");

            GameSession.HealPips(50);
            Check(GameSession.Pips == 20, "hearts: heal clamps to max");

            GameSession.SetCheckpoint("arena", new UnityEngine.Vector2(5f, 7f));
            Check(GameSession.HasCheckpoint && GameSession.RespawnLevel == "arena", "hearts: checkpoint stored");

            GameSession.ResetRun();
            Check(!GameSession.HasCheckpoint && GameSession.Pips == 20, "hearts: reset clears checkpoint");
        }

        // ------------------------------------------------------------------ Урон
        static void TestHitInfo()
        {
            HitInfo miss = HitInfo.Make(4, UnityEngine.Vector2.zero, UnityEngine.Vector2.zero, 3f, HitKind.Light);
            Check(Math.Abs(miss.Direction.x - 1f) < 0.001f && Math.Abs(miss.Direction.y) < 0.001f, "hit: zero direction -> right");
            Check(!miss.Parryable, "hit: light attack is not parryable");
            Check(miss.Damage == 4, "hit: damage kept");

            HitInfo enemy = HitInfo.Make(3, UnityEngine.Vector2.zero, new UnityEngine.Vector2(-1f, 1f), 6f, HitKind.Enemy);
            Check(enemy.Parryable, "hit: enemy attack is parryable");
            Check(Math.Abs(enemy.Direction.magnitude - 1f) < 0.001f, "hit: direction normalized");
        }

        // ------------------------------------------------------------------ Локализация
        static void TestLocalization()
        {
            L.SetLanguage(true);
            string ru = L.T("ui.play");
            L.SetLanguage(false);
            string en = L.T("ui.play");

            Check(!string.IsNullOrEmpty(ru), "loc: ru string");
            Check(!string.IsNullOrEmpty(en), "loc: en string");
            Check(ru != en, "loc: languages differ (" + ru + " / " + en + ")");

            L.SetLanguage(true);
            string counter = L.T("ui.deaths", 3);
            Check(counter.Contains("3"), "loc: formatting with args");

            // Проверка кодировки исходников: кириллица должна дожить до строки.
            string title = L.T("ui.title");
            bool hasCyrillic = false;
            for (int i = 0; i < title.Length; i++)
            {
                if (title[i] >= '\u0400' && title[i] <= '\u04FF')
                {
                    hasCyrillic = true;
                    break;
                }
            }

            Check(hasCyrillic, "loc: RU source decoded as UTF-8 (Cyrillic present)");

            string missing = L.T("nope.key");
            Check(missing.Contains("nope.key"), "loc: missing key is visible");
        }

        // ------------------------------------------------------------------ Координаты и утилиты
        static void TestCoordinates()
        {
            var rt = new LevelRuntime { Width = 10, Height = 20 };
            rt.Cells = new char[10 * 20];
            for (int i = 0; i < rt.Cells.Length; i++)
            {
                rt.Cells[i] = '.';
            }

            rt.Cells[5 * 10 + 3] = '#';

            Check(rt.Cell(3, 5) == '#', "grid: cell index row-major");
            Check(rt.Cell(-1, 0) == '#', "grid: negative x is solid");
            Check(rt.Cell(0, 999) == '#', "grid: out of bounds is solid");

            UnityEngine.Vector2 center = rt.CellCenter(3, 5);
            Check(Math.Abs(center.x - 3.5f) < 0.001f, "grid: cell center x");
            Check(Math.Abs(center.y - 14.5f) < 0.001f, "grid: cell center y (rows from top)");

            UnityEngine.Vector2 floor = rt.CellFloor(3, 5);
            Check(Math.Abs(floor.y - 14f) < 0.001f, "grid: cell floor y");

            Check(LevelCatalog.GuessFromScene("02_Arena") == "arena", "scene: arena name");
            Check(LevelCatalog.GuessFromScene("01_Tutorial") == "tutorial", "scene: tutorial name");
            Check(LevelCatalog.GuessFromScene("") == "tutorial", "scene: empty name -> tutorial");

            Check(Math.Abs(Util.Approach(0f, 10f, 3f) - 3f) < 0.001f, "util: approach up");
            Check(Math.Abs(Util.Approach(9f, 10f, 3f) - 10f) < 0.001f, "util: approach clamps");
            Check(Math.Abs(Util.Sign0(-5f) + 1f) < 0.001f, "util: sign0 negative");
            Check(Math.Abs(Util.Sign0(0f)) < 0.001f, "util: sign0 zero");
        }

        // ------------------------------------------------------------------ Инварианты дизайна
        static void TestDesignInvariants()
        {
            float g = PlayerController.Gravity;
            float jumpHeight = PlayerController.JumpSpeed * PlayerController.JumpSpeed / (2f * g);
            Check(jumpHeight >= 2.2f, "design: jump height " + jumpHeight.ToString("0.00") + " >= 2.2 (2-клеточные уступы)");

            float upTime = PlayerController.JumpSpeed / g;
            float downTime = (float)Math.Sqrt(2f * jumpHeight / (g * PlayerController.FallGravityMul));
            float airTime = upTime + downTime;
            float jumpDistance = PlayerController.RunSpeed * airTime;
            Check(jumpDistance >= 3.6f, "design: jump distance " + jumpDistance.ToString("0.00") + " >= 3.6 (ямы 3 клетки)");

            float wallGain = PlayerController.WallJumpY * PlayerController.WallJumpY / (2f * g);
            Check(wallGain >= 1.9f, "design: wall jump gain " + wallGain.ToString("0.00") + " >= 1.9");

            float wallReach = PlayerController.WallJumpX * upTime;
            Check(wallReach >= 2.9f, "design: wall jump reach " + wallReach.ToString("0.00") + " >= 2.9 (колодец 3 клетки)");

            float parryWindow = PlayerController.ParryWindowEnd - PlayerController.ParryWindowStart;
            Check(parryWindow >= 0.15f && parryWindow <= 0.25f, "design: parry window " + parryWindow.ToString("0.00") + " в [0.15, 0.25]");

            Check(PlayerController.ParryDuration > PlayerController.ParryWindowEnd, "design: parry recovery exists");
            Check(PlayerController.DodgeIFrameEnd < PlayerController.DodgeDuration, "design: dodge i-frames end before roll ends");
            Check(PlayerController.InvulnAfterHit > 0.5f, "design: post-hit invulnerability");
            Check(GameSession.MaxHearts == 5, "design: 5 hearts");
            Check(GameSession.PipsPerHeart == 4, "design: 4 pips");
        }

        // ------------------------------------------------------------------ Хелперы
        static void Check(bool condition, string message)
        {
            checks++;
            if (!condition)
            {
                failures++;
                Console.WriteLine("  FAIL: " + message);
            }
        }
    }
}
