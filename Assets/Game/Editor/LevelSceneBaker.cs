using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.Tilemaps;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Запекает статику уровней (пол/платформы/шипы/декор) в Prefab с настоящими Tilemap'ами:
    /// ресурсы уровней больше не собираются из ASCII в рантайме — ASCII остаётся расстановкой
    /// сущностей (враги, двери, боссы, интерактив), а геометрия и декор приходят из Prefab.
    ///
    /// Запуск: Unity -batchmode -executeMethod Puppeteers.EditorTools.LevelSceneBaker.BakeAll
    /// (или меню Tools/Puppeteers/Bake Levels).
    /// </summary>
    public static class LevelSceneBaker
    {
        const string BakeFolder = "Assets/Game/Resources/Levels/baked";
        const string AssetFolder = "Assets/Game/Tiles";

        static readonly string[] LevelIds =
        {
            "tutorial", "arena", "foyer", "opera", "circus", "trial", "workshop",
            // Акт III: генерируются Tools/staging/act3/gen_act3_levels.py
            "ice", "corridor", "cabinet"
        };

        [MenuItem("Tools/Puppeteers/Bake Levels (Tilemap + Prefab)")]
        public static void BakeMenu()
        {
            BakeAll();
        }

        public static void BakeAll()
        {
            Directory.CreateDirectory(AssetFolder);
            Directory.CreateDirectory(BakeFolder);
            AssetDatabase.Refresh();

            Material lit = LitMaterialAsset();
            Material additive = AdditiveMaterialAsset();

            Sprite spikes = SpriteAsset("Art/env/spikes", "SpikesSprite", P.Base, 64f);
            Sprite curtain = SpriteAsset("Art/env/curtain", "CurtainSprite", P.Center);
            Sprite pillar = SpriteAsset("Art/env/pillar", "PillarSprite", P.Base);
            Sprite wardrobe = SpriteAsset("Art/env/wardrobe", "WardrobeSprite", P.Base);
            Sprite desk = SpriteAsset("Art/env/desk", "DeskSprite", P.Base);
            Sprite chandelier = SpriteAsset("Art/env/chandelier", "ChandelierSprite", P.Limb);
            Sprite rope = SpriteAsset("Art/env/rope", "RopeSprite", P.Center);
            Sprite glow = SpriteAsset("Art/fx/glow", "GlowSprite", P.Center);

            for (int i = 0; i < LevelIds.Length; i++)
            {
                string id = LevelIds[i];
                string biome = BiomeTheme.BiomeFor(id);

                Sprite wallSprite = SpriteAsset("Art/env/tiles/" + biome + "/wall", biome + "WallSprite", P.Center);
                TileBase wallTile = wallSprite != null
                    ? TileAsset(biome + "WallTile", wallSprite)
                    : WallTileAsset();

                Sprite topSprite = SpriteAsset("Art/env/tiles/" + biome + "/top", biome + "TopSprite", P.Center);
                if (topSprite == null)
                {
                    topSprite = SpriteAsset("Art/env/plank", "PlankSprite", P.Center);
                }

                // Платформа: свой env/tiles/<biome>/platform, если он есть (иначе — top, как в BiomeTheme).
                Sprite platformSprite = topSprite;
                string platformPath = BiomeTheme.PlatformSprite(id);
                if (platformPath.StartsWith("env/tiles/") && platformPath != BiomeTheme.TopSprite(id))
                {
                    Sprite ownPlatform = SpriteAsset("Art/" + platformPath, biome + "PlatformSprite", P.Center);
                    if (ownPlatform != null)
                    {
                        platformSprite = ownPlatform;
                    }
                }

                // Биомные шипы: env/tiles/<biome>/hazard (PPU 64 / P.Base); fallback — общий env/spikes.
                Sprite hazard = spikes;
                string hazardPath = BiomeTheme.HazardSprite(id);
                if (hazardPath.StartsWith("env/tiles/"))
                {
                    Sprite ownHazard = SpriteAsset("Art/" + hazardPath, biome + "HazardSprite", P.Base, 64f);
                    if (ownHazard != null)
                    {
                        hazard = ownHazard;
                    }
                }

                // Мягкая тень под кромкой и платформами: общая shadow.png, тёмный тинт по биому.
                Sprite shadow = null;
                string shadowPath = BiomeTheme.ShadowSprite(id);
                if (shadowPath != null)
                {
                    shadow = SpriteAsset("Art/" + shadowPath, "ShadowSprite", P.Center);
                }

                BakeLevel(id, wallTile, lit, additive, topSprite, platformSprite, hazard, shadow,
                    curtain, pillar, wardrobe, desk, chandelier, rope, glow);
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("LEVEL-BAKE OK: " + LevelIds.Length + " prefabs in " + BakeFolder);
        }

        // ------------------------------------------------------------------ Запекание уровня
        static void BakeLevel(string id, TileBase wallTile, Material lit, Material additive, Sprite topSprite,
            Sprite platformSprite, Sprite hazard, Sprite shadow, Sprite curtain, Sprite pillar, Sprite wardrobe,
            Sprite desk, Sprite chandelier, Sprite rope, Sprite glow)
        {
            LevelDef def = LevelCatalog.Get(id);
            if (def == null)
            {
                Debug.LogError("LEVEL-BAKE: no level def for " + id);
                return;
            }

            LevelRuntime rt = LevelBuilder.CreateRuntime(def, null, "Baked_" + id);

            BuildSolidTilemap(rt, wallTile, lit);
            BuildTops(rt, topSprite, shadow, lit);
            BuildPlatforms(rt, platformSprite, shadow, lit);
            BuildHazards(rt, hazard, lit);
            BuildDecor(rt, lit, additive, curtain, pillar, wardrobe, desk, chandelier, rope, glow);

            string path = BakeFolder + "/" + id + ".prefab";
            PrefabUtility.SaveAsPrefabAsset(rt.Root.gameObject, path);
            Object.DestroyImmediate(rt.Root.gameObject);
            Debug.Log("LEVEL-BAKE: " + path);
        }

        // ------------------------------------------------------------------ Твёрдый пол: Tilemap
        static void BuildSolidTilemap(LevelRuntime rt, TileBase wallTile, Material lit)
        {
            var gridGo = new GameObject("SolidGrid");
            gridGo.layer = Layers.Ground;
            gridGo.transform.SetParent(rt.Root, false);
            var grid = gridGo.AddComponent<Grid>();
            grid.cellSize = new Vector3(1f, 1f, 0f);

            var mapGo = new GameObject("WallTilemap");
            mapGo.layer = Layers.Ground;
            mapGo.transform.SetParent(gridGo.transform, false);

            var tilemap = mapGo.AddComponent<Tilemap>();
            var tileRenderer = mapGo.AddComponent<TilemapRenderer>();
            tileRenderer.sharedMaterial = lit;
            tileRenderer.sortingOrder = Sorting.Level - 20;

            for (int y = 0; y < rt.Height; y++)
            {
                for (int x = 0; x < rt.Width; x++)
                {
                    if (rt.Cell(x, y) != '#')
                    {
                        continue;
                    }

                    var cell = new Vector3Int(x, rt.Height - 1 - y, 0);
                    tilemap.SetTile(cell, wallTile);
                    // Тинт статики общий с ASCII-fallback (лёд/золото Акта III).
                    tilemap.SetColor(cell, LevelBuilder.StaticTint(rt.Def.Id, false));
                }
            }

            var tileCollider = mapGo.AddComponent<TilemapCollider2D>();
            tileCollider.compositeOperation = Collider2D.CompositeOperation.Merge;

            var body = mapGo.AddComponent<Rigidbody2D>();
            body.bodyType = RigidbodyType2D.Static;
            body.simulated = true;

            var composite = mapGo.AddComponent<CompositeCollider2D>();
            composite.geometryType = CompositeCollider2D.GeometryType.Polygons;
            composite.generationType = CompositeCollider2D.GenerationType.Synchronous;
        }

        // ------------------------------------------------------------------ Доски по верхним кромкам
        static void BuildTops(LevelRuntime rt, Sprite topSprite, Sprite shadow, Material lit)
        {
            var tops = new GameObject("Tops");
            tops.transform.SetParent(rt.Root, false);

            for (int y = 0; y < rt.Height; y++)
            {
                int x = 0;
                while (x < rt.Width)
                {
                    bool exposed = rt.Cell(x, y) == '#' && (y == 0 || rt.Cell(x, y - 1) != '#');
                    if (!exposed)
                    {
                        x++;
                        continue;
                    }

                    int run = 1;
                    while (x + run < rt.Width && rt.Cell(x + run, y) == '#'
                           && (y == 0 || rt.Cell(x + run, y - 1) != '#'))
                    {
                        run++;
                    }

                    float cx = x + run * 0.5f;
                    float topY = rt.Height - y;
                    MakeTiled(tops.transform, "Top", topSprite, lit, new Vector2(run, 0.34f),
                        new Vector3(cx, topY - 0.17f, 0f), Sorting.Level - 10,
                        BiomeTheme.TopTint(rt.Def.Id));
                    AddShadow(tops.transform, shadow, lit, rt.Def.Id, cx, run, topY, 0.34f, Sorting.Level - 10);
                    x += run;
                }
            }
        }

        // ------------------------------------------------------------------ Односторонние платформы
        static void BuildPlatforms(LevelRuntime rt, Sprite platformSprite, Sprite shadow, Material lit)
        {
            var go = new GameObject("OneWay");
            go.layer = Layers.OneWay;
            go.transform.SetParent(rt.Root, false);
            var effector = go.AddComponent<PlatformEffector2D>();
            effector.useOneWay = true;
            effector.surfaceArc = 160f;
            effector.useSideFriction = false;
            effector.useSideBounce = false;

            var visuals = new GameObject("PlatformVisuals");
            visuals.transform.SetParent(rt.Root, false);

            for (int y = 0; y < rt.Height; y++)
            {
                int x = 0;
                while (x < rt.Width)
                {
                    if (rt.Cell(x, y) != '=')
                    {
                        x++;
                        continue;
                    }

                    int run = 1;
                    while (x + run < rt.Width && rt.Cell(x + run, y) == '=')
                    {
                        run++;
                    }

                    float cx = x + run * 0.5f;
                    float topY = rt.Height - y;
                    var box = go.AddComponent<BoxCollider2D>();
                    box.size = new Vector2(run, 0.26f);
                    box.offset = new Vector2(cx, topY - 0.13f);
                    box.usedByEffector = true;

                    MakeTiled(visuals.transform, "Platform", platformSprite, lit, new Vector2(run, 0.26f),
                        new Vector3(cx, topY - 0.13f, 0f), Sorting.Level - 5,
                        BiomeTheme.PlatformTint(rt.Def.Id));
                    AddShadow(visuals.transform, shadow, lit, rt.Def.Id, cx, run, topY, 0.26f, Sorting.Level - 5);
                    x += run;
                }
            }
        }

        // ------------------------------------------------------------------ Шипы
        static void BuildHazards(LevelRuntime rt, Sprite spikesSprite, Material lit)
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

                    var sr = NewSprite(visuals.transform, "Spikes", spikesSprite, lit);
                    sr.transform.localPosition = new Vector3(floor.x, floor.y, 0f);
                    sr.sortingOrder = Sorting.Level - 4;
                    // Светлые остриё/контур/glow уже в hazard.png → белый тинт (как в ASCII-fallback).
                    sr.color = BiomeTheme.HazardTint(rt.Def.Id);
                }
            }
        }

        // ------------------------------------------------------------------ Декор
        static void BuildDecor(LevelRuntime rt, Material lit, Material additive, Sprite curtain, Sprite pillar,
            Sprite wardrobe, Sprite desk, Sprite chandelier, Sprite rope, Sprite glow)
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

                    // Фаза 2: старые плоские C/p/w/T/z/r заменены живописью bg_* и новыми акцентами.
                    // (раньше бейкер оставлял Desk/Wardrobe/Chandelier/Rope в prefab'ах —
                    //  именно они давали «оранжевые коробки» и повторы на фоне).
                    if (c == 'C' || c == 'p' || c == 'w' || c == 'T' || c == 'z' || c == 'r')
                    {
                        continue;
                    }

                    switch (c)
                    {
                        case 'C':
                        {
                            SpriteRenderer sr = MakeTiled(decor.transform, "Curtain", curtain, lit,
                                new Vector2(3.2f, Mathf.Max(6f, top - floor.y)),
                                new Vector3(floor.x, (top + floor.y) * 0.5f, 0f),
                                Sorting.BackdropMid,
                                LevelBuilder.DecorTint(rt.Def.Id, 'C', new Color(0.7f, 0.66f, 0.7f, 0.95f)));
                            sr.name = "Curtain";
                            break;
                        }

                        case 'p':
                        {
                            var sr = NewSprite(decor.transform, "Pillar", pillar, lit);
                            sr.transform.localPosition = new Vector3(floor.x, floor.y, 0f);
                            sr.sortingOrder = Sorting.DecorBack;
                            sr.color = LevelBuilder.DecorTint(rt.Def.Id, 'p', new Color(0.82f, 0.78f, 0.8f));
                            break;
                        }

                        case 'w':
                        {
                            var sr = NewSprite(decor.transform, "Wardrobe", wardrobe, lit);
                            sr.transform.localPosition = new Vector3(floor.x, floor.y, 0f);
                            sr.transform.localScale = new Vector3(1.15f, 1.15f, 1f);
                            sr.sortingOrder = Sorting.DecorBack + 1;
                            sr.color = LevelBuilder.DecorTint(rt.Def.Id, 'w', new Color(0.92f, 0.88f, 0.9f));
                            break;
                        }

                        case 'T':
                        {
                            var sr = NewSprite(decor.transform, "Desk", desk, lit);
                            sr.transform.localPosition = new Vector3(floor.x, floor.y, 0f);
                            sr.transform.localScale = new Vector3(1.5f, 1.5f, 1f);
                            sr.sortingOrder = Sorting.LevelBack + 2;
                            sr.color = LevelBuilder.DecorTint(rt.Def.Id, 'T', new Color(0.95f, 0.9f, 0.9f));
                            break;
                        }

                        case 'z':
                        {
                            var sr = NewSprite(decor.transform, "Chandelier", chandelier, lit);
                            sr.transform.localPosition = new Vector3(floor.x, floor.y, 0f);
                            sr.transform.localScale = new Vector3(1.2f, 1.2f, 1f);
                            sr.sortingOrder = Sorting.DecorBack + 2;
                            sr.color = LevelBuilder.DecorTint(rt.Def.Id, 'z', new Color(1f, 0.95f, 0.85f));
                            LightingRig.CreatePoint(decor.transform, new Vector2(floor.x, floor.y - 1.4f),
                                LevelBuilder.DecorLightColor(rt.Def.Id, 'z'), 10f,
                                LevelBuilder.DecorLightIntensity(rt.Def.Id, 'z'));
                            break;
                        }

                        case 'r':
                        {
                            SpriteRenderer sr = MakeTiled(decor.transform, "Rope", rope, lit,
                                new Vector2(0.14f, Mathf.Max(3f, top - floor.y)),
                                new Vector3(floor.x, (top + floor.y) * 0.5f, 0f),
                                Sorting.DecorBack + 1,
                                LevelBuilder.DecorTint(rt.Def.Id, 'r', new Color(0.6f, 0.55f, 0.5f, 0.9f)));
                            sr.name = "Rope";
                            break;
                        }

                        case 'o':
                        {
                            var gl = NewSprite(decor.transform, "Spot", glow, additive);
                            gl.transform.localPosition = new Vector3(floor.x, floor.y + 0.15f, 0f);
                            gl.transform.localScale = new Vector3(7.5f, 2.2f, 1f);
                            gl.sortingOrder = Sorting.Lighting;
                            Color poolColor = LevelBuilder.DecorLightColor(rt.Def.Id, 'o');
                            gl.color = new Color(poolColor.r, poolColor.g, poolColor.b, 0.17f);
                            LightingRig.CreatePoint(decor.transform, new Vector2(floor.x, floor.y + 2.4f),
                                LevelBuilder.DecorLightColor(rt.Def.Id, 'o'), 8f,
                                LevelBuilder.DecorLightIntensity(rt.Def.Id, 'o'));
                            break;
                        }
                    }
                }
            }
        }

        // ------------------------------------------------------------------ Тень под кромкой/платформой
        /// <summary>
        /// Мягкая тень под верхней кромкой/платформой: общий shadow.png (alpha-градиент),
        /// тёмный полупрозрачный тинт по биому. Рисуется ниже кромки, коллайдеров не добавляет.
        /// </summary>
        static void AddShadow(Transform parent, Sprite shadow, Material lit, string levelId, float cx,
            float run, float topY, float stripHeight, int stripOrder)
        {
            if (shadow == null)
            {
                return;
            }

            const float shadowHeight = 0.25f; // нативная высота shadow.png при PPU 256
            float top = topY - stripHeight + 0.09f;
            MakeTiled(parent, "EdgeShadow", shadow, lit, new Vector2(run, shadowHeight),
                new Vector3(cx, top - shadowHeight * 0.5f, 0f), stripOrder - 2, BiomeTheme.ShadowTint(levelId));
        }

        // ------------------------------------------------------------------ Утилиты
        static SpriteRenderer NewSprite(Transform parent, string name, Sprite sprite, Material material)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = sprite;
            if (material != null)
            {
                sr.sharedMaterial = material;
            }

            return sr;
        }

        static SpriteRenderer MakeTiled(Transform parent, string name, Sprite sprite, Material material,
            Vector2 size, Vector3 position, int order, Color tint)
        {
            SpriteRenderer sr = NewSprite(parent, name, sprite, material);
            sr.transform.localPosition = position;
            sr.drawMode = SpriteDrawMode.Tiled;
            sr.tileMode = SpriteTileMode.Continuous;
            sr.size = size;
            sr.sortingOrder = order;
            sr.color = tint;
            return sr;
        }

        static Sprite SpriteAsset(string resourcePath, string name, Vector2 pivot, float ppu = Art.Ppu)
        {
            string assetPath = AssetFolder + "/" + name + ".asset";
            Sprite existing = AssetDatabase.LoadAssetAtPath<Sprite>(assetPath);
            if (existing != null)
            {
                return existing;
            }

            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Game/Resources/" + resourcePath + ".png");
            if (tex == null)
            {
                Debug.LogError("LEVEL-BAKE: texture missing " + resourcePath);
                return null;
            }

            Sprite sprite = Sprite.Create(tex, new Rect(0f, 0f, tex.width, tex.height), pivot, ppu, 0,
                SpriteMeshType.FullRect);
            sprite.name = name;
            AssetDatabase.CreateAsset(sprite, assetPath);
            return sprite;
        }

        static TileBase WallTileAsset()
        {
            return TileAsset("WallTile", SpriteAsset("Art/env/wall", "WallSprite", P.Center));
        }

        /// <summary>Создаёт (или переиспользует) Tile-ассет с Grid-коллайдером для тайлмапа уровня.</summary>
        static TileBase TileAsset(string name, Sprite sprite)
        {
            string path = AssetFolder + "/" + name + ".asset";
            TileBase existing = AssetDatabase.LoadAssetAtPath<TileBase>(path);
            if (existing != null)
            {
                Tile existingTile = existing as Tile;
                if (existingTile != null)
                {
                    existingTile.flags = TileFlags.None;
                }
                return existing;
            }

            if (sprite == null)
            {
                return null;
            }

            var tile = ScriptableObject.CreateInstance<Tile>();
            tile.sprite = sprite;
            tile.colliderType = Tile.ColliderType.Grid;
            tile.color = Color.white;
            // Без этого Tilemap.SetColor игнорируется (LockColor) и биомные тинты не работают.
            tile.flags = TileFlags.None;
            AssetDatabase.CreateAsset(tile, path);
            return tile;
        }

        static Material LitMaterialAsset()
        {
            string path = AssetFolder + "/TileLit.mat";
            Material existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing != null)
            {
                return existing;
            }

            Shader shader = Shader.Find("Universal Render Pipeline/2D/Sprite-Lit-Default");
            if (shader == null)
            {
                Debug.LogWarning("LEVEL-BAKE: Sprite-Lit-Default shader not found");
                return null;
            }

            var mat = new Material(shader);
            mat.name = "TileLit";
            AssetDatabase.CreateAsset(mat, path);
            return mat;
        }

        static Material AdditiveMaterialAsset()
        {
            string path = AssetFolder + "/TileAdditive.mat";
            Material existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing != null)
            {
                return existing;
            }

            Shader shader = Shader.Find("Sprites/Default");
            if (shader == null)
            {
                shader = Shader.Find("Unlit/Transparent");
            }

            var mat = new Material(shader);
            mat.name = "TileAdditive";
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.One);
            mat.SetInt("_ZWrite", 0);
            mat.DisableKeyword("_ALPHATEST_ON");
            mat.EnableKeyword("_ALPHABLEND_ON");
            mat.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            mat.renderQueue = 3000;
            AssetDatabase.CreateAsset(mat, path);
            return mat;
        }
    }
}
