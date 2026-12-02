# Головы (heads pass) — интеграционная записка

Пакет собран художником голов в `Tools/staging/heads/`. В `Assets/` и код **ничего не
менялось** — это staging-поставка: 12 PNG, превью и `manifest.json`.

## 0. Текущее состояние интеграции (на момент сдачи пакета)

Пока пакет рисовался, другая ветка работ уже **скопировала эти PNG в
`Assets/Game/Resources/Art/heads/`** и прописала `headSprite = "heads/head_*"` в
`GameBalance.EnsureDefaults` и `BossPuppet.BossHeadSprite` (12 файлов побайтно совпадают
со staging — проверено SHA-256). Но **рантайм-фикс `ResolvePart` ещё не применён**, поэтому
в текущем виде эти пути не загрузятся: `Art.Get` вернёт `Missing` (белый кружок). Пункт 3
ниже — единственный обязательный блокер; после него вся картинка должна появиться без других
правок скелета или анимации.

## 1. Что лежит в пакете

```
Tools/staging/heads/
  head_usher.png            head_conductor.png       head_chandelier.png     head_clown.png
  head_porter.png           head_violinist.png       head_juggler.png        head_warden.png
  head_judge.png            head_trainee.png         head_boss.png           head_player_final.png
  manifest.json             INTEGRATION.md           README.md
  preview/contact_sheet.png            # все 12 в ряд с подписями (запрошено)
  preview/contact_sheet_ingame.png     # силуэт на 160/96/64/40 px
  preview/torso_join_lineup.png        # голова на своём костюмном торсе, рекомендуемый headScale
  preview/neck_closeup.png             # 2.2× зум на стык шеи и воротника
  src/gen_heads.py, src/heads_lib.py, src/build_manifest.py, src/make_preview.py
```

Контракт спрайта — как у `Assets/Game/Resources/Art/player/head*.png`:

| Параметр | Значение |
|---|---|
| холст | 160 × 160 px |
| режим | RGBA, прозрачный фон |
| PPU | 256 |
| пивот | `P.Head` = `(0.5, 0.0)` — низ по центру, задаётся в коде через `Art.Get(path, P.Head)` |
| шея | тёмный столбик, доходит до нижней кромки; нижняя строка непрозрачна по центру x=80 |
| непрозрачная доля | 0.43–0.63 (требование 25–75 %) |
| стык с торсом | голова перекрывает верх торса на 18.56 px (0.0725 u); шея тёмная, воротники тёмные — шва не видно |

Все 12 файлов проверены PIL: `160×160`, `RGBA`, альфа, bbox, шея (низ по центру, ширина
34–48 px после контура), прозрачные углы, касание нижней кромки. Подробности — в
`manifest.json` → `heads[].validation`.

## 2. Кому какая голова

| id | Персонаж | Кому в игре | Костюм | headScale |
|---|---|---|---|---|
| `head_usher` | Швейцар-ключник | `EnemyKind.Usher`; Grunt в Фойе | `foyer_usher` | 1.00 |
| `head_porter` | Носильщик | `EnemyKind.Porter`, `Executioner` | `foyer_porter` | 0.97 |
| `head_conductor` | Дирижёр «Мэтр Такт» | `EnemyKind.Conductor` | `opera_conductor` | 1.05 |
| `head_violinist` | Скрипач «Первая скрипка» | `EnemyKind.Violinist`; Grunt в Опере | `opera_violinist` | 1.00 |
| `head_chandelier` | Люстра-обманка | `opera.chandelier` (EnemyKind ещё нет — P1) | `opera_chandelier` | 0.96 |
| `head_juggler` | Жонглёр «Трибль» | `EnemyKind.Juggler`; Grunt в Цирке | `circus_juggler` | 1.00 |
| `head_clown` | Клоун-хлопушка «Пистон» | `EnemyKind.Clown` | `circus_clown` | 0.94 |
| `head_warden` | Смотритель арены | `EnemyKind.Warden`, `Guard` | `foyer_guard` | 1.00 |
| `head_judge` | Слепой судья | `EnemyKind.Judge` | `shadow` | 1.05 |
| `head_trainee` | Спотыкающийся служка | `EnemyKind.Trainee` | `player` | 1.05 |
| `head_boss` | Кристиан, Администратор | `boss.usher` (по умолчанию у боссов), `boss.shadow` | `boss_usher` | 1.15 |
| `head_player_final` | Бездушный — финальная маска | финал / кат-сцена, зеркальный двойник | `player` / `foyer_mirror` | 1.28 |

«Голова-башня» (`head_tower`) не рисовалась: у смотрителя уже глухой шлем `head_warden`,
а слот башни закрыт шлемом. Вместо неё сделан `head_player_final`.

## 3. Рекомендуемая схема интеграции (Resources/Art/heads + headSprite)

> **Статус:** пункты 1–2 уже сделаны (файлы лежат в `Assets/.../heads/`, поля заполнены),
> остался только обязательный пункт 3 — фикс `ResolvePart`; без него белые круги останутся.

1. Скопировать PNG в `Assets/Game/Resources/Art/heads/` (имена оставить `head_<id>.png`).
   `ArtImporter.cs` сам ставит для всего под `Resources/Art/`: Sprite, PPU 256, без сжатия
   и мип-мапов. Пивот в мете не важен — он задаётся в рантайме через `Art.Get(path, P.Head)`.
2. В `EnemyBalance`/`BossBalance` проставить `headSprite = "heads/head_usher"` и
   `headScale` из таблицы выше (головы уже покрашены; тинт — см. риск №2).
3. **Обязательный фикс `PuppetRig.ResolvePart`.** Сейчас это и есть причина «белых кругов»:
   `Build` передаёт в `Part(...)` уже полные пути `"player/head_staff"`, а `ResolvePart`
   добавляет ещё префикс `"player/"` → ищется `"player/player/head_staff"` → `Art.Missing`
   (белый кружок). То же с `weaponSprite` (`player/blade` → `player/player/blade`), поэтому
   у кукол пропадает и оружие. Минимальный диф — рано возвращать уже квалифицированный путь:

```csharp
// PuppetRig.cs, ResolvePart:
Sprite ResolvePart(string part, Vector2 pivot)
{
    // headSprite/weaponSprite приходят уже с модулем ("player/head", "heads/head_usher")
    if (part.IndexOf('/') >= 0)
    {
        Sprite direct = Art.Get(part, pivot);
        if (direct != Art.Missing)
        {
            return direct;
        }
        if (PuppetCostume.Exists(CostumeId))
        {
            string leaf = part.Substring(part.LastIndexOf('/') + 1);
            Sprite costumeOverride = Art.Get(PuppetCostume.PartPath(CostumeId, leaf), pivot);
            if (costumeOverride != Art.Missing)
            {
                return costumeOverride;
            }
        }
        return direct;   // Missing — осознанный fallback
    }

    // ниже — старое поведение для «голых» имён частей (torso, arm_upper, …)
    ...
}
```

После этого `headSprite = "heads/head_usher"` работает без других правок скелета:
`PuppetRig` создаёт голову с `P.Head`, `head.localScale = headScale`, анимация не меняется.

4. Куда именно вписать значения (минимальный набор):
   * `GameBalance.EnsureDefaults()` — у каждого `AddEnemy(...)`:
     `headSprite = "heads/head_usher"`, `headScale = 1.00f`, и т.п.; `Grunt` резолвить по
     локации (Фойе → `head_usher`, Опера → `head_violinist`, Цирк → `head_juggler`),
     `Executioner` → `head_porter`, `Guard` → `head_warden`.
   * `boss.usher` (он же default в `BossPuppet.Configure`) → `headSprite = "heads/head_boss"`.
     `boss.shadow` тоже может использовать `head_boss` (тинт тёмный) или `head_player_final`.
     `boss.richter`/`boss.bonnie` оставить `head_richter`/`head_bonnie`.
   * `BossPuppet` передаёт `headScale` жёстко `1.15f` (строка ~198) — рекомендация 1.15
     совпадает, правки не нужны. Если хочется per-boss — добавить `BossBalance.headScale`
     и передавать его.
   * `PlayerController.Awake` — базовый герой остаётся `"player/head"`, `1.28f`.
     Для финала: добавить в `PuppetRig` метод `SetHead(string headSprite, float scale)`
     (менять `head` sprite + localScale) или отдельный флаг в `PlayerController`
     (`"heads/head_player_final"`, `1.28f`) — по триггеру финала/кат-сцены.

### Альтернатива без папки `heads/`

Если не хочется нового неймспейса — положить файлы в
`Assets/Game/Resources/Art/player/head_usher.png` и писать
`headSprite = "player/head_usher"`. Схема загрузки та же (`Art.Get(path, P.Head)`), фикс
`ResolvePart` всё равно нужен. Плюс: рядом с базовыми головами; минус: папка `player/`
перестаёт быть «только герой», а `check_art_refs.py` и доки проще вести отдельной `heads/`.

## 4. Почему нельзя просто «положить в costumes/<id>/head.png» (без кода)

`ResolvePart` действительно сначала пробует `costumes/<costumeId>/head`, но только для
«голого» имени `head`. Сейчас `headSprite` — уже готовый путь (`player/head_staff`), поэтому
до этой ветки дело не доходит: без фикса `ResolvePart`/`ResolveSprite` любые новые головы
(в `player/`, `heads/` или `costumes/`) в игре не появятся. Фикс выше — предпосылка любой
схемы. Для костюмов (в будущем) per-costume `head.png` поддержан в патче: если рядом с
полным путём найдётся `costumes/<costumeId>/<leaf>.png`, он имеет приоритет.

## 5. Проверка после копирования

1. `powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1` — импорт без ошибок.
2. `powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1` — `[PUPPETEERS-SMOKE] PASS`.
3. `powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1` — глазами:
   у швейцара кивер с бляхой, у дирижёра пенсне и высокий воротник, у судьи парик и повязка,
   у смотрителя шлем, у Кристиана золотая улыбка; шеи не «плывут» при ходьбе и наклонах.
4. Локально арт можно проверить без Unity: `python Tools/staging/heads/src/build_manifest.py`
   и `python Tools/staging/heads/src/make_preview.py` (PIL/numpy, ~2 c).

## 6. Риски

1. **Белые круги = путь, а не арт.** Пока `ResolvePart` не исправлен, новые головы не
   загрузятся вообще; сам баг бьёт и по текущим `head_*`, и по оружию. Это первый чек-лист.
2. **Тинт.** `EnemyBalance.tint`/`BossBalance.tint` красят весь риг, включая голову.
   Костюмные персонажи уже рассчитаны на белый тинт; для них поставить `tint ≈ Color.white`
   (или чуть тёплый), иначе лица/золото станут грязными. Для боссов текущие тинты
   (0.72–0.85) допустимы, но проверить скриншотами.
3. **headScale двигает голову вокруг нижнего пивота** — шея остаётся на месте, голова растёт
   вверх/в стороны. Поэтому значения 0.94–1.05 безопасны; `head_boss` = 1.15 автоматически
   совпадает с `BossPuppet`; `head_player_final` = 1.28 как у базового героя.
4. **Огонь люстры «запечён» в спрайт.** 4 свечи горят, 1 погасла (задумка «Погасшая»).
   Если геймплею нужны состояния «свеча погашена», проще сделать 2 варианта спрайта
   (или накладывать VFX гашения) — иначе огоньки будут гореть даже после отстрела.
5. **Повязка судьи и огонь в глазу героя тоже запечены.** Для «слуха»/слепоты судьи и для
   состояния «Бездушный без искры» понадобятся варианты/оверлеи, если геймплей этого потребует.
6. **`EnemyKind.Chandelier` в коде пока нет** (`PuppetEnemy.EnemyKind` без Chandelier/Mirror,
   хотя docs/15 их упоминает). `head_chandelier` готов, но подключится вместе с P1-врагом.
7. **Стиль.** Головы нарисованы в той же «чернильно-янтарной» палитре `Palette.cs`
   (+ смеси и зерно), но это 2D-живопись, а базовые `head*.png` — Blender-рендер. При
   сравнении лоб в лоб разница фактур видна; в игре (тёмный свет, 40–70 px) силуэт и палитра
   совпадают. Если заказчик захочет «как Blender» — потребуется 3D-пайплайн, это отдельный
   спринт, а не правка этих PNG.
8. **Не запускать `Tools/gen_art_characters.py`** после копирования в `player/`: он
   перезапишет `player/head.png` (см. docs/09). Наши головы лежат отдельно и его не касаются.
9. **Имена.** Файлы и `headSprite` — строчная латиница, `head_<id>`; не переименовывать после
   интеграции, `manifest.json` служит картой.
