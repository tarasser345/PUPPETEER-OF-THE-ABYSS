# Источники и опорные строки (для сверки INVENTORY.md)

Снимок: 2026-12-14 21:07–21:20, HEAD `f7673d8`; рабочее дерево уже содержит WIP-правки фонов (см. §2.4 INVENTORY.md).

## Документы
- `docs/12_STORY.md` — §1 герой/Кукловод, §2 боссы/твист, §4 канон афиш, §5 реализация.
- `docs/13_POSTERS.md` — 9 листов + тексты (voice в таблице отсутствует, описан в 12/24).
- `docs/15_ENEMIES.md` — 13 врагов, состав локаций, арт-бюджет.
- `docs/17_LEVELS.md` — LDtk-карты, 5 уникальных локаций (без arena/акта III).
- `docs/18_COSTUMES.md` — 15 наборов + кто носит.
- `docs/20_HEADS_WEAPONS.md` — 12 голов / 15 оружий, «что осталось».
- `docs/21_ACT2.md` — workshop, boss.puppeteer, 28 PNG.
- `docs/22_RECEPTION_REDESIGN.md` — ресепшн Кристиана, афиши/трофеи.
- `docs/23_ACT3_FINALE.md` — ice/corridor/cabinet, boss.black/director, тинты/ambience, финал.
- `docs/24_IDEAS_ROUND2.md` — бестиарий (13/7), 15 достижений, §8 канон.
- `docs/03_ART_PIPELINE.md`, `docs/09_ART_BLENDER.md` — PPU/пивоты, легаси-рендеры.
- `README.md` — маршрут, боссы (строки ~297–325), «Враги/мир».

## Код (ключевые строки)
- `Assets/Game/Scripts/Player/PuppetCostume.cs:60–105` — `ForEnemy` (вкл. workshop-ветку и Grunt по levelId); `:108–129` — `ForBoss` (black→BossRichter, director→BossPuppeteer, default→BossUsher); `:32–33` NoScarf; `:49–57` Exists.
- `Assets/Game/Scripts/Player/PuppetRig.cs:73–102` — Create + сброс тинта для костюмов; `:104–144` Build; `:158–183` ResolvePart; `:119–120` headScale.
- `Assets/Game/Scripts/Player/PlayerController.cs:269–270` — герой: `player/head` 1.28, `player/blade`.
- `Assets/Game/Scripts/Enemies/PuppetEnemy.cs:6–24` — `EnemyKind` (16, Dummy=2); `:126–194` — Setup (ассет → UniqueHead/Weapon → Warden shield); `:253–289` — UniqueHead/UniqueWeapon; `:884–905` — EnemyFactory; `:814` — kill-hook.
- `Assets/Game/Scripts/Enemies/BossPuppet.cs:141–180` — Configure; `:189–219` — BossHeadSprite; `:222–241` — BossWeaponSprite (shadow → default `player/blade`); `:243–270` — BuildVisuals (withScarf, SetTint для black/director).
- `Assets/Game/Scripts/Data/GameBalance.cs:53–509` — EnsureDefaults; `Assets/Game/Resources/Data/GameBalance.asset:110–855` — фактический YAML (15 видов, 7 боссов).
- `Assets/Game/Scripts/Data/EnemyBalance.cs:29–58`, `BossBalance.cs:31–46` — поля вида/костюма.
- `Assets/Game/Scripts/Level/LevelBuilder.cs:559–584` — EnemyFor; `:609–812` — BuildEntities (символы, K/R/B, G, W, Y, N, X, Q); `:815–831` — ambush Mirror/Chandelier; `:457–556` — декор; `:261–371` — StaticTint/DecorTint/DecorLightColor.
- `Assets/Game/Scripts/Level/ParallaxBackdrop.cs` (HEAD): `PaintedKey` 112–139, `PaintedTint` 142–156; в рабочем дереве изменён (новый `env/bg_<id>`).
- `Assets/Game/Scripts/Level/PosterWall.cs:21–62` — споты; `:64–114` — create/gating (workshop/voice); `:130–157` — stamps; `:159–185` — PlacePoster.
- `Assets/Game/Scripts/Level/Playbill.cs:39–95` — сборка (афиша-подложка); `:98–131` — PosterFor.
- `Assets/Game/Scripts/Level/TraderKris.cs:41–56` — спрайт; `:66–167` — ресепшн v2/фолбэк; `:170–195` — рамы; `:242–302` — трофеи; `:356–386` — подписи ПАЛ.
- `Assets/Game/Scripts/Core/CutsceneDirector.cs:99–110` — endPoster (workshop); `:291–293` — end2; `:339–344` — финал скрывает постер; `:386–391` — возврат workshop.
- `Assets/Game/Scripts/Level/LevelAmbience.cs:83–101` — только акт III; `:111–131` — тинты; `:161–236` — частицы; `:238–322` — glow/свет; `:354–542` — декор; `:644–681` — процедурная виньетка.
- `Assets/Game/Scripts/Level/ShadowSecret.cs:20–60` — спавн boss.shadow; `TrialArena.cs:83–108` — волны; `ChandelierMimic.cs:30–104` — люстра; `TrainingDummy.cs:31–69` — мёртвый класс; `CurtainProp.cs:50–180` — секреты V; `Door.cs:18–52` — замки.
- `Assets/Game/Scripts/Core/GameBootstrap.cs:133–207` — LoadLevel; `:245–273` — end/end2/end3; `:509–676` — возвраты после боссов; `:24–87` — старт без титульного экрана.
- `Assets/Game/Scripts/UI/Hud.cs:193,249–255,423–432,899` — PNG; `BestiaryPanel.cs:1074–1109` — 13/7; `:1596–1629` — EnemyIdFor; `WorldMap.cs:197–286` — 9 комнат; `:19` — «быстрого перемещения нет».
- `Assets/Game/Editor/LevelSceneBaker.cs:22–27` — 10 LevelIds; `BuildGame.cs:22–29` — 2 сцены (01_Tutorial, 02_Arena); `RuntimeSmokeTest.cs:483` — GoToLevel("circus"); `ShotRunner.cs` — без arena.
- `Assets/Game/Scripts/Core/LightningRig.cs` — `ApplyLevelMood` (ice/corridor/cabinet; иначе default); `Palette.cs` — палитра; `Art.cs:26–32` — PPU/TilingPaths; `:59–93` — загрузка.

## Ассеты
- `Assets/Game/Resources/Art/**` — 209 PNG (HEAD); полный индекс и статусы — `ASSET_INDEX.tsv`.
- `Assets/Game/Resources/Levels/*.txt` (10), `baked/*.prefab` (10), `Assets/Game/LevelSources/*.ldtk` (6).
- WIP (не HEAD): `Art/env/bg_{foyer,opera,circus,trial}.png` 2048×1152 + изменённый `ParallaxBackdrop.cs` (21:15–21:17).

## Сверка staging vs Assets
- Хеши совпали: weapons (15 общих), heads (12 общих), posters (12), trophies (7); act2 heads/weapons/env/props — совпали.
- В Assets есть сверх staging: `weapons/weapon_hammer|weapon_needle|weapon_scissors`, `heads/head_apprentice|head_doll|head_puppeteer` (act2).
- Staging-превью (`contact_sheet*`, `_preview_contact_sheet`) — не рантайм.

