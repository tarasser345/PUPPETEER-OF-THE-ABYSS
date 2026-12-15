using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Собирает уровень из ASCII-карты: коллайдеры, тайловые спрайты, декор, врагов, двери, подсказки.
    /// Геометрия — жадное разбиение на прямоугольники (без «швов» между коллайдерами).
    /// </summary>
    public static class LevelBuilder
    {
        static readonly string[] TutorialKeys =
        {
            "tut.move", "tut.jump", "tut.wall", "tut.combo", "tut.ranged",
            "tut.parry", "tut.dodge", "tut.door", "tut.dummy"
        };

        public static LevelRuntime Build(GameContext ctx)
        {
            LevelDef def = ctx.Def;
            LevelRuntime rt = CreateRuntime(def, ctx.World);

            ParallaxBackdrop.Create(rt);
            DepthWings.Create(rt);
            PosterWall.Create(rt);
            ShadowSecret.BeginLevel();
            // Атмосфера Акта III (тинт/частицы/кристаллы/свечи) — только визуал, без коллайдеров.
            LevelAmbience.Create(rt, ctx);
            GameAudio.PlayTheme(GameAudio.ThemeForLevel(rt.Def.Id));

            if (!TryAttachBaked(rt))
            {
                // Резервный путь: уровни без запечённого префаба собираются из ASCII как раньше.
                BuildSolids(rt);
                BuildPlatforms(rt);
                BuildHazards(rt);
                BuildDecor(rt);
            }

            // Phase 4: тело платформ добавляется поверх любого пути (в т.ч. baked-префаба):
            // не требует перезапекания и не меняет коллизии.
            BuildPlatformBodies(rt);
            BuildEntities(rt, ctx);

            ShowLevelIntro(rt, ctx);

            return rt;
        }

        /// <summary>Первое посещение — титул-карточка и реплика; повторное — голос зала.</summary>
        static void ShowLevelIntro(LevelRuntime rt, GameContext ctx)
        {
            string id = rt.Def.Id;
            bool hasIntro = id == "tutorial" || id == "foyer" || id == "opera" || id == "circus"
                            || id == "trial" || id == "workshop"
                            || id == "ice" || id == "corridor" || id == "cabinet";
            if (!hasIntro)
            {
                return;
            }

            bool first = GameSession.VisitLevel(id);
            if (first)
            {
                if (ctx.Hud != null)
                {
                    ctx.Hud.ShowTitle("intro." + id + ".card");
                    ctx.Hud.ShowSubtitle("intro." + id + ".line", 2.8f);
                }
            }
            else
            {
                HallVoice.OnLevelEnter(id);
            }
        }

        /// <summary>Готовит пустой рантайм уровня: сетка, границы, корневой объект.</summary>
        public static LevelRuntime CreateRuntime(LevelDef def, Transform parent, string rootName = null)
        {
            var rootGo = new GameObject(rootName ?? ("Level_" + def.Id));
            if (parent != null)
            {
                rootGo.transform.SetParent(parent, false);
            }

            var rt = new LevelRuntime
            {
                Def = def,
                Root = rootGo.transform,
                Width = def.Width,
                Height = def.Height
            };

            rt.Cells = new char[def.Width * def.Height];
            for (int y = 0; y < def.Height; y++)
            {
                string row = y < def.Rows.Length ? def.Rows[y] : string.Empty;
                for (int x = 0; x < def.Width; x++)
                {
                    rt.Cells[y * def.Width + x] = x < row.Length ? row[x] : '.';
                }
            }

            rt.Bounds = new Bounds(
                new Vector3(def.Width * 0.5f, def.Height * 0.5f, 0f),
                new Vector3(def.Width, def.Height, 1f));

            return rt;
        }

        /// <summary>
        /// Статика уровня (геометрия + декор) берётся из запечённого Prefab+Tilemap,
        /// если он есть в Resources/Levels/baked. Иначе — строим из ASCII.
        /// </summary>
        static bool TryAttachBaked(LevelRuntime rt)
        {
            GameObject prefab = Resources.Load<GameObject>("Levels/baked/" + rt.Def.Id);
            if (prefab == null)
            {
                return false;
            }

            GameObject instance = Object.Instantiate(prefab, rt.Root);
            instance.name = "BakedLevel";

            Collider2D[] colliders = instance.GetComponentsInChildren<Collider2D>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                Collider2D collider = colliders[i];
                if (collider != null && collider.gameObject.layer == Layers.OneWay)
                {
                    rt.OneWay.Add(collider);
                }
            }

            return true;
        }

        // ------------------------------------------------------------------ Твёрдые блоки
        /// <summary>
        /// Текстура стен локации: биомный набор env/tiles/&lt;biome&gt;/wall или старый env/wall.
        /// </summary>
        public static string WallSpritePath(string levelId)
        {
            return BiomeTheme.WallSprite(levelId);
        }

        public static void BuildSolids(LevelRuntime rt)
        {
            int w = rt.Width;
            int h = rt.Height;
            var solid = new bool[w, h];

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    solid[x, y] = rt.Cell(x, y) == '#';
                }
            }

            var colliders = new GameObject("Solids");
            colliders.layer = Layers.Ground;
            colliders.transform.SetParent(rt.Root, false);

            var visuals = new GameObject("SolidVisuals");
            visuals.transform.SetParent(rt.Root, false);

            var used = new bool[w, h];
            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    if (!solid[x, y] || used[x, y])
                    {
                        continue;
                    }

                    int runW = 1;
                    while (x + runW < w && solid[x + runW, y] && !used[x + runW, y])
                    {
                        runW++;
                    }

                    int runH = 1;
                    while (y + runH < h)
                    {
                        bool ok = true;
                        for (int i = 0; i < runW; i++)
                        {
                            if (!solid[x + i, y + runH] || used[x + i, y + runH])
                            {
                                ok = false;
                                break;
                            }
                        }

                        if (!ok)
                        {
                            break;
                        }

                        runH++;
                    }

                    for (int yy = 0; yy < runH; yy++)
                    {
                        for (int xx = 0; xx < runW; xx++)
                        {
                            used[x + xx, y + yy] = true;
                        }
                    }

                    float cx = x + runW * 0.5f;
                    float cy = h - y - runH * 0.5f;

                    var box = colliders.AddComponent<BoxCollider2D>();
                    box.size = new Vector2(runW, runH);
                    box.offset = new Vector2(cx, cy);

                    var sr = Art.Tiled(WallSpritePath(rt.Def.Id), visuals.transform, new Vector2(runW, runH),
                        new Vector3(cx, cy, 0f), Sorting.Level - 20, StaticTint(rt.Def.Id, false));
                    sr.name = "Wall";
                }
            }

            // Верхние кромки: доски, на которых стоят персонажи.
            var tops = new GameObject("Tops");
            tops.transform.SetParent(rt.Root, false);
            for (int y = 0; y < h; y++)
            {
                int x = 0;
                while (x < w)
                {
                    bool exposed = solid[x, y] && (y == 0 || !solid[x, y - 1]);
                    if (!exposed)
                    {
                        x++;
                        continue;
                    }

                    int run = 1;
                    while (x + run < w && solid[x + run, y] && (y == 0 || !solid[x + run, y - 1]))
                    {
                        run++;
                    }

                    float cx = x + run * 0.5f;
                    float topY = h - y;
                    Art.Tiled(BiomeTheme.TopSprite(rt.Def.Id), tops.transform, new Vector2(run, 0.34f),
                        new Vector3(cx, topY - 0.17f, 0f), Sorting.Level - 10, StaticTint(rt.Def.Id, true));
                    AddEdgeShadow(tops.transform, rt.Def.Id, cx, run, topY, 0.34f, Sorting.Level - 10);

                    x += run;
                }
            }
        }

        // ------------------------------------------------------------------ Односторонние платформы
        /// <summary>
        /// Тинт статики локации: новых PNG нет — холодный лёд дворца и золото кабинета
        /// получаются умножением цвета существующих тайлов. Значения общие с
        /// LevelSceneBaker, чтобы ASCII-fallback и baked-prefab выглядели одинаково.
        /// </summary>
        public static Color StaticTint(string levelId, bool plank)
        {
            return plank ? BiomeTheme.TopTint(levelId) : BiomeTheme.WallTint(levelId);
        }

        /// <summary>Тинт декора по локации (ASCII-fallback и LevelSceneBaker используют одно и то же).</summary>
        public static Color DecorTint(string levelId, char symbol, Color fallback)
        {
            switch (levelId)
            {
                case "ice":
                    switch (symbol)
                    {
                        case 'C':
                            return new Color(0.50f, 0.62f, 0.86f, 0.95f);
                        case 'p':
                            return new Color(0.72f, 0.82f, 0.97f);
                        case 'w':
                            return new Color(0.52f, 0.62f, 0.82f);
                        case 'T':
                            return new Color(0.64f, 0.76f, 0.94f);
                        case 'z':
                            return new Color(0.86f, 0.94f, 1f);
                        case 'r':
                            return new Color(0.70f, 0.80f, 0.95f, 0.9f);
                    }

                    break;
                case "corridor":
                    switch (symbol)
                    {
                        case 'C':
                            return new Color(0.64f, 0.52f, 0.56f, 0.95f);
                        case 'p':
                            return new Color(0.62f, 0.54f, 0.48f);
                        case 'w':
                            return new Color(0.74f, 0.62f, 0.52f);
                        case 'T':
                            return new Color(0.80f, 0.70f, 0.58f);
                        case 'z':
                            return new Color(0.94f, 0.84f, 0.68f);
                        case 'r':
                            return new Color(0.64f, 0.56f, 0.48f, 0.9f);
                    }

                    break;
                case "cabinet":
                    switch (symbol)
                    {
                        case 'C':
                            return new Color(0.82f, 0.62f, 0.60f, 0.95f);
                        case 'p':
                            return new Color(0.92f, 0.78f, 0.58f);
                        case 'w':
                            return new Color(0.92f, 0.80f, 0.64f);
                        case 'T':
                            return new Color(0.95f, 0.84f, 0.66f);
                        case 'z':
                            return new Color(1f, 0.90f, 0.72f);
                        case 'r':
                            return new Color(0.72f, 0.58f, 0.46f, 0.9f);
                    }

                    break;
            }

            return fallback;
        }

        /// <summary>Цвет точечного света декора (софиты/люстры/пятна) по локации.</summary>
        public static Color DecorLightColor(string levelId, char symbol)
        {
            switch (levelId)
            {
                case "ice":
                    return symbol == 'z' ? new Color(0.72f, 0.86f, 1f) : new Color(0.66f, 0.82f, 1f);
                case "corridor":
                    return new Color(1f, 0.76f, 0.50f);
                case "cabinet":
                    return new Color(1f, 0.76f, 0.44f);
                default:
                    return symbol == 'z' ? new Color(1f, 0.82f, 0.55f) : new Color(1f, 0.80f, 0.50f);
            }
        }

        /// <summary>Сила точечного света декора по локации.</summary>
        public static float DecorLightIntensity(string levelId, char symbol)
        {
            switch (levelId)
            {
                case "ice":
                    return symbol == 'z' ? 1.35f : 1.05f;
                case "corridor":
                    return 0.9f;
                case "cabinet":
                    return symbol == 'z' ? 1.5f : 1.15f;
                default:
                    return symbol == 'z' ? 1.5f : 1.1f;
            }
        }

        public static void BuildPlatforms(LevelRuntime rt)
        {
            var go = new GameObject("OneWay");
            go.layer = Layers.OneWay;
            go.transform.SetParent(rt.Root, false);

            var effector = go.AddComponent<PlatformEffector2D>();
            effector.useOneWay = true;
            effector.surfaceArc = 160f;
            effector.useSideFriction = false;
            effector.useSideBounce = false;

            var tops = new GameObject("PlatformVisuals");
            tops.transform.SetParent(rt.Root, false);

            int w = rt.Width;
            for (int y = 0; y < rt.Height; y++)
            {
                int x = 0;
                while (x < w)
                {
                    if (rt.Cell(x, y) != '=')
                    {
                        x++;
                        continue;
                    }

                    int run = 1;
                    while (x + run < w && rt.Cell(x + run, y) == '=')
                    {
                        run++;
                    }

                    float cx = x + run * 0.5f;
                    float topY = rt.Height - y;

                    var box = go.AddComponent<BoxCollider2D>();
                    box.size = new Vector2(run, 0.26f);
                    box.offset = new Vector2(cx, topY - 0.13f);
                    box.usedByEffector = true;
                    rt.OneWay.Add(box);

                    Art.Tiled(BiomeTheme.PlatformSprite(rt.Def.Id), tops.transform, new Vector2(run, 0.26f),
                        new Vector3(cx, topY - 0.13f, 0f), Sorting.Level - 5, StaticTint(rt.Def.Id, true));
                    AddEdgeShadow(tops.transform, rt.Def.Id, cx, run, topY, 0.26f, Sorting.Level - 5);

                    x += run;
                }
            }
        }

        /// <summary>
        /// Phase 4: плотное «тело» односторонних платформ под золотой кромкой.
        /// Раньше были только тонкие 0.26 юнита — парящие золотые линии. Теперь под кромкой
        /// лежит приглушённая биомная кладка (0.62 юнита), и уступы читаются как каменные/деревянные
        /// полки локации, а не как разметка. Коллизия не меняется (верх остаётся на topY).
        /// Работает поверх и ASCII-сборки, и baked-префабов (не требует перезапекания).
        /// </summary>
        static void BuildPlatformBodies(LevelRuntime rt)
        {
            var root = new GameObject("PlatformBodies");
            root.transform.SetParent(rt.Root, false);

            int w = rt.Width;
            for (int y = 0; y < rt.Height; y++)
            {
                int x = 0;
                while (x < w)
                {
                    if (rt.Cell(x, y) != '=')
                    {
                        x++;
                        continue;
                    }

                    int run = 1;
                    while (x + run < w && rt.Cell(x + run, y) == '=')
                    {
                        run++;
                    }

                    float cx = x + run * 0.5f;
                    float topY = rt.Height - y;
                    AddPlatformBody(root.transform, rt.Def.Id, cx, run, topY);
                    x += run;
                }
            }
        }

        static void AddPlatformBody(Transform parent, string levelId, float cx, float run, float topY)
        {
            const float bodyHeight = 0.62f;
            string path = BiomeTheme.WallSprite(levelId);
            if (string.IsNullOrEmpty(path))
            {
                return;
            }

            Color tint = BiomeTheme.WallTint(levelId);
            // Нижняя кладка темнее верхней кромки: она уходит в глубину, а не спорит с ней.
            tint = new Color(tint.r * 0.80f, tint.g * 0.80f, tint.b * 0.82f, 1f);
            Art.Tiled(path, parent, new Vector2(run, bodyHeight),
                new Vector3(cx, topY - 0.26f - bodyHeight * 0.5f, 0f), Sorting.Level - 6, tint);
        }

        /// <summary>
        /// Мягкая тень под верхней кромкой/платформой: общий shadow.png (256x64, alpha-градиент),
        /// тёмный полупрозрачный тинт по биому. Рисуется ниже кромки, коллайдеров не добавляет.
        /// </summary>
        static void AddEdgeShadow(Transform parent, string levelId, float cx, float run, float topY,
            float stripHeight, int stripOrder)
        {
            string path = BiomeTheme.ShadowSprite(levelId);
            if (path == null)
            {
                return;
            }

            const float shadowHeight = 0.25f; // нативная высота shadow.png при PPU 256
            float top = topY - stripHeight + 0.09f;
            SpriteRenderer sr = Art.Tiled(path, parent, new Vector2(run, shadowHeight),
                new Vector3(cx, top - shadowHeight * 0.5f, 0f), stripOrder - 2, BiomeTheme.ShadowTint(levelId));
            sr.name = "EdgeShadow";
        }

        // ------------------------------------------------------------------ Шипы
        public static void BuildHazards(LevelRuntime rt)
        {
            var go = new GameObject("Hazards");
            go.layer = Layers.Hazard;
            go.transform.SetParent(rt.Root, false);

            var visuals = new GameObject("HazardVisuals");
            visuals.transform.SetParent(rt.Root, false);

            for (int y = 0; y < rt.Height; y++)
            {
                for (int x = 0; x < rt.Width; x++)
                {
                    if (rt.Cell(x, y) != '^')
                    {
                        continue;
                    }

                    Vector2 floor = rt.CellFloor(x, y);
                    var box = go.AddComponent<BoxCollider2D>();
                    box.size = new Vector2(0.9f, 0.5f);
                    box.offset = floor + new Vector2(0f, 0.25f);

                    // Биомные шипы (env/tiles/<biome>/hazard): крупные, со светлым контуром и
                    // свечением; если файла нет — прежний env/spikes. Оба варианта 64x48, PPU 64, P.Base.
                    string hazardPath = BiomeTheme.HazardSprite(rt.Def.Id);
                    SpriteRenderer spikes = Util.NewRenderer("Spikes", visuals.transform, Sorting.Level - 4);
                    spikes.transform.localPosition = new Vector3(floor.x, floor.y, 0f);
                    spikes.sprite = Art.Get(hazardPath, P.Base, 64f);
                    spikes.drawMode = SpriteDrawMode.Simple;
                    spikes.color = BiomeTheme.HazardTint(rt.Def.Id);
                }
            }
        }

        // ------------------------------------------------------------------ Декор
        public static void BuildDecor(LevelRuntime rt)
        {
            var decor = new GameObject("Decor");
            decor.transform.SetParent(rt.Root, false);
            float top = rt.Height;

            for (int y = 0; y < rt.Height; y++)
            {
                for (int x = 0; x < rt.Width; x++)
                {
                    char c = rt.Cell(x, y);
                    Vector2 floor = rt.CellFloor(x, y);

                    // Живописные 16:9-фоны (bg_*) уже содержат собственные портьеры и колонны;
                    // старые тайловые C/p перекрывали главную архитектуру и выбивались из палитры.
                    // Фаза 2: старые плоские портьеры/колонны/шкафы/столы/люстры/канаты
                    // (C, p, w, T, z, r) полностью заменены живописью bg_* и новыми акцентами.
                    // Игровые объекты (V, L, D, S, a/b/g, боссы) создаются в BuildEntities.
                    if (c == 'C' || c == 'p' || c == 'w' || c == 'T' || c == 'z' || c == 'r')
                    {
                        continue;
                    }

                    switch (c)
                    {
                        case 'C':
                        {
                            var sr = Art.Tiled("env/curtain", decor.transform,
                                new Vector2(3.2f, Mathf.Max(6f, top - floor.y)),
                                new Vector3(floor.x, (top + floor.y) * 0.5f, 0f),
                                Sorting.BackdropMid,
                                DecorTint(rt.Def.Id, 'C', new Color(0.7f, 0.66f, 0.7f, 0.95f)));
                            sr.name = "Curtain";
                            break;
                        }

                        case 'p':
                        {
                            var sr = Util.NewRenderer("Pillar", decor.transform, Sorting.DecorBack);
                            sr.transform.position = new Vector3(floor.x, floor.y, 0f);
                            sr.sprite = Art.Get("env/pillar", P.Base);
                            sr.color = DecorTint(rt.Def.Id, 'p', new Color(0.82f, 0.78f, 0.8f));
                            break;
                        }

                        case 'w':
                        {
                            var sr = Util.NewRenderer("Wardrobe", decor.transform, Sorting.DecorBack + 1);
                            sr.transform.position = new Vector3(floor.x, floor.y, 0f);
                            sr.sprite = Art.Get("env/wardrobe", P.Base);
                            sr.transform.localScale = new Vector3(1.15f, 1.15f, 1f);
                            sr.color = DecorTint(rt.Def.Id, 'w', new Color(0.92f, 0.88f, 0.9f));
                            break;
                        }

                        case 'T':
                        {
                            var sr = Util.NewRenderer("Desk", decor.transform, Sorting.LevelBack + 2);
                            sr.transform.position = new Vector3(floor.x, floor.y, 0f);
                            sr.sprite = Art.Get("env/desk", P.Base);
                            sr.transform.localScale = new Vector3(1.5f, 1.5f, 1f);
                            sr.color = DecorTint(rt.Def.Id, 'T', new Color(0.95f, 0.9f, 0.9f));
                            break;
                        }

                        case 'z':
                        {
                            var sr = Util.NewRenderer("Chandelier", decor.transform, Sorting.DecorBack + 2);
                            sr.sprite = Art.Get("env/chandelier", P.Limb);
                            sr.transform.position = new Vector3(floor.x, floor.y, 0f);
                            sr.transform.localScale = new Vector3(1.2f, 1.2f, 1f);
                            sr.color = DecorTint(rt.Def.Id, 'z', new Color(1f, 0.95f, 0.85f));
                            LightingRig.CreatePoint(decor.transform,
                                new Vector2(floor.x, floor.y - 1.4f),
                                DecorLightColor(rt.Def.Id, 'z'), 10f,
                                DecorLightIntensity(rt.Def.Id, 'z'));
                            break;
                        }

                        case 'r':
                        {
                            var sr = Art.Tiled("env/rope", decor.transform,
                                new Vector2(0.14f, Mathf.Max(3f, top - floor.y)),
                                new Vector3(floor.x, (top + floor.y) * 0.5f, 0f),
                                Sorting.DecorBack + 1,
                                DecorTint(rt.Def.Id, 'r', new Color(0.6f, 0.55f, 0.5f, 0.9f)));
                            sr.name = "Rope";
                            break;
                        }

                        case 'o':
                        {
                            var glow = Util.NewRenderer("Spot", decor.transform, Sorting.Lighting);
                            glow.sprite = Art.Glow;
                            glow.transform.position = new Vector3(floor.x, floor.y + 0.15f, 0f);
                            glow.transform.localScale = new Vector3(7.5f, 2.2f, 1f);
                            Color poolColor = DecorLightColor(rt.Def.Id, 'o');
                            glow.color = new Color(poolColor.r, poolColor.g, poolColor.b, 0.17f);
                            glow.sharedMaterial = Art.AdditiveMaterial();

                            LightingRig.CreatePoint(decor.transform,
                                new Vector2(floor.x, floor.y + 2.4f),
                                DecorLightColor(rt.Def.Id, 'o'), 8f,
                                DecorLightIntensity(rt.Def.Id, 'o'));
                            break;
                        }
                    }
                }
            }
        }

        /// <summary>Свои враги у каждой локации (P0-бестиарий).</summary>
        static EnemyKind EnemyFor(char symbol, string levelId)
        {
            switch (levelId)
            {
                case "foyer":
                    return symbol == 'b' ? EnemyKind.Porter
                        : symbol == 'g' ? EnemyKind.Guard : EnemyKind.Usher;
                case "opera":
                    return symbol == 'b' ? EnemyKind.Conductor
                        : symbol == 'g' ? EnemyKind.Guard : EnemyKind.Violinist;
                case "circus":
                    return symbol == 'b' ? EnemyKind.Strongman
                        : symbol == 'g' ? EnemyKind.Clown : EnemyKind.Juggler;
                case "ice":
                    // Ледовый дворец: фарфоровая стража дворца (a — обычный, b — палач, g — щитоносец).
                    return symbol == 'b' ? EnemyKind.Executioner
                        : symbol == 'g' ? EnemyKind.Guard : EnemyKind.Grunt;
                case "corridor":
                    // Коридор Возвращения — только элита: палачи/судьи/смотрители.
                    return symbol == 'b' ? EnemyKind.Judge
                        : symbol == 'g' ? EnemyKind.Warden : EnemyKind.Executioner;
                default:
                    return symbol == 'b' ? EnemyKind.Executioner
                        : symbol == 'g' ? EnemyKind.Guard : EnemyKind.Grunt;
            }
        }

        /// <summary>Очищена ли локация (враги исчезают после победы над её боссом).</summary>
        static bool LevelCleared(string levelId)
        {
            switch (levelId)
            {
                case "foyer":
                    return GameSession.BossDefeated;
                case "opera":
                    return GameSession.RichterDefeated;
                case "circus":
                    return GameSession.BonnieDefeated;
                case "workshop":
                    return GameSession.PuppeteerDefeated;
                case "ice":
                    return GameSession.BlackDefeated;
                case "corridor":
                case "cabinet":
                    return GameSession.DirectorDefeated;
                default:
                    return false;
            }
        }

        // ------------------------------------------------------------------ Сущности
        static void BuildEntities(LevelRuntime rt, GameContext ctx)
        {
            var entities = new GameObject("Entities");
            entities.transform.SetParent(rt.Root, false);

            for (int y = 0; y < rt.Height; y++)
            {
                for (int x = 0; x < rt.Width; x++)
                {
                    char c = rt.Cell(x, y);
                    Vector2 floor = rt.CellFloor(x, y);

                    switch (c)
                    {
                        case 'P':
                            rt.PlayerSpawn = floor + new Vector2(0f, 0.02f);
                            break;

                        case 'L':
                            rt.Lanterns.Add(Checkpoint.Create(entities.transform, floor));
                            break;

                        case 'D':
                            rt.Door = Door.Create(entities.transform, floor, rt.Def.NextLevel);
                            break;

                        case 'V':
                            string curtainKey = rt.Def.Id + ":" + x;
                            if (!GameSession.CutCurtains.Contains(curtainKey))
                            {
                                CurtainProp.Create(entities.transform, floor, rt.Def.Id, curtainKey);
                            }

                            break;

                        case 'S':
                            SpotlightProp.Create(entities.transform, floor);
                            break;

                        case 'a':
                            if (!LevelCleared(rt.Def.Id))
                            {
                                rt.AddEnemy(EnemyFactory.Spawn(EnemyFor('a', rt.Def.Id), entities.transform, floor, rt));
                            }

                            break;

                        case 'b':
                            if (!LevelCleared(rt.Def.Id))
                            {
                                rt.AddEnemy(EnemyFactory.Spawn(EnemyFor('b', rt.Def.Id), entities.transform, floor, rt));
                            }

                            break;

                        case 'd':
                            rt.AddEnemy(EnemyFactory.Spawn(
                                rt.Def.Id == "tutorial" ? EnemyKind.Trainee : EnemyKind.Dummy,
                                entities.transform, floor, rt));
                            break;

                        case 'g':
                            if (!LevelCleared(rt.Def.Id))
                            {
                                rt.AddEnemy(EnemyFactory.Spawn(EnemyFor('g', rt.Def.Id), entities.transform, floor, rt));
                            }

                            break;

                        case 'K':
                            if (rt.Def.Id == "workshop")
                            {
                                if (!GameSession.PuppeteerDefeated)
                                {
                                    rt.AddEnemy(BossPuppet.Spawn(entities.transform, floor, "boss.puppeteer"));
                                }
                            }
                            else if (rt.Def.Id == "ice")
                            {
                                if (!GameSession.BlackDefeated)
                                {
                                    rt.AddEnemy(BossPuppet.Spawn(entities.transform, floor, "boss.black"));
                                }
                            }
                            else if (rt.Def.Id == "cabinet")
                            {
                                if (!GameSession.DirectorDefeated)
                                {
                                    rt.AddEnemy(BossPuppet.Spawn(entities.transform, floor, "boss.director"));
                                }
                            }
                            else if (!GameSession.BossDefeated)
                            {
                                rt.AddEnemy(BossPuppet.Spawn(entities.transform, floor));
                            }

                            break;

                        case 'R':
                            if (!GameSession.RichterDefeated)
                            {
                                rt.AddEnemy(BossPuppet.Spawn(entities.transform, floor, "boss.richter"));
                            }

                            break;

                        case 'B':
                            if (!GameSession.BonnieDefeated)
                            {
                                rt.AddEnemy(BossPuppet.Spawn(entities.transform, floor, "boss.bonnie"));
                            }

                            break;

                        case 'X':
                            if (GameSession.BonnieDefeated && GameSession.RelicTicket)
                            {
                                Door.Create(entities.transform, floor, "end");
                            }

                            break;

                        case 'Q':
                            if (!GameSession.TrialCleared)
                            {
                                TrialGate.Create(entities.transform, floor);
                            }

                            break;

                        case 'Y':
                            if (GameSession.BossDefeated)
                            {
                                BowSpot.Create(entities.transform, floor);
                            }

                            break;

                        case 'G':
                            if (rt.Def.Id == "foyer")
                            {
                                Playbill.Create(entities.transform, floor, "playbill.foyer.title", "playbill.foyer.body");
                            }
                            else if (rt.Def.Id == "opera")
                            {
                                Playbill.Create(entities.transform, floor, "playbill.opera.title", "playbill.opera.body");
                            }
                            else if (rt.Def.Id == "circus")
                            {
                                Playbill.Create(entities.transform, floor, "playbill.circus.title", "playbill.circus.body");
                            }
                            else if (rt.Def.Id == "workshop")
                            {
                                Playbill.Create(entities.transform, floor, "workshop.playbill.title",
                                    "workshop.playbill.body");
                            }
                            else if (rt.Def.Id == "ice")
                            {
                                Playbill.Create(entities.transform, floor, "playbill.ice.title",
                                    "playbill.ice.body");
                            }
                            else if (rt.Def.Id == "corridor")
                            {
                                Playbill.Create(entities.transform, floor, "playbill.corridor.title",
                                    "playbill.corridor.body");
                            }

                            break;

                        case 'W':
                            if (!GameSession.TrialCleared)
                            {
                                TrialArena.Create(entities.transform, floor, rt);
                            }

                            break;

                        case 'N':
                            if (GameSession.BossDefeated)
                            {
                                TraderKris.Create(entities.transform, floor);
                            }

                            break;

                        case 'm':
                            PendulumTrap.Create(entities.transform, floor + new Vector2(0f, 7f));
                            break;
                    }

                    if (rt.Def.Id == "tutorial" && c >= '1' && c <= '9')
                    {
                        int idx = c - '1';
                        if (idx < TutorialKeys.Length)
                        {
                            rt.Zones.Add(TutorialZone.Create(entities.transform, floor, TutorialKeys[idx]));
                        }
                    }
                }
            }

            SpawnAmbushEnemies(rt, entities);
        }

        /// <summary>Секретные засады локаций: зеркальный двойник (Фойе) и люстры (Опера).</summary>
        static void SpawnAmbushEnemies(LevelRuntime rt, GameObject entities)
        {
            if (rt.Def.Id == "foyer" && !GameSession.BossDefeated)
            {
                Vector2 floor;
                if (FindFloor(rt, 90, out floor))
                {
                    rt.AddEnemy(EnemyFactory.Spawn(EnemyKind.Mirror, entities.transform, floor, rt));
                }
            }

            if (rt.Def.Id == "opera" && !GameSession.RichterDefeated)
            {
                SpawnChandelier(rt, entities, 54);
                SpawnChandelier(rt, entities, 118);
            }
        }

        static void SpawnChandelier(LevelRuntime rt, GameObject entities, int column)
        {
            Vector2 floor;
            if (!FindFloor(rt, column, out floor))
            {
                return;
            }

            ChandelierMimic.Create(entities.transform, floor + new Vector2(0f, 4.6f), floor);
        }

        static bool FindFloor(LevelRuntime rt, int column, out Vector2 floor)
        {
            floor = Vector2.zero;
            int col = Mathf.Clamp(column, 0, rt.Width - 1);
            for (int y = 1; y < rt.Height; y++)
            {
                if (rt.Cell(col, y) == '.' && rt.Cell(col, y - 1) == '#')
                {
                    floor = rt.CellFloor(col, y);
                    return true;
                }
            }

            return false;
        }
    }
}
