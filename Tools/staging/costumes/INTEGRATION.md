# Костюмы PuppetRig — интеграционная заметка

Пакет собран агентом-костюмером в `Tools/staging/costumes/` (в `Assets/` намеренно ничего не
менялось). Здесь 15 полных наборов тела куклы: 4 босса, 10 врагов по локациям и базовый герой.
Каждый набор — отдельная папка `<costumeId>` с PNG-частями того же холста, что и
`Assets/Game/Resources/Art/player/*.png`, поэтому `PuppetRig` собирает куклу **без правок
анимации**: меняются только пути спрайтов.

## 1. Что куда копировать

```
Tools/staging/costumes/<id>/{torso,arm_upper,arm_lower,leg_upper,leg_lower,foot}.png
                             [+ scarf.png]                →  Assets/Game/Resources/Art/costumes/<id>/...
```

Итоговая структура в игре:

```
Assets/Game/Resources/Art/costumes/
  boss_usher/ boss_richter/ boss_bonnie/ shadow/
  foyer_usher/ foyer_porter/ foyer_guard/ foyer_mirror/
  opera_conductor/ opera_violinist/ opera_chandelier/
  circus_juggler/ circus_strongman/ circus_clown/
  player/
```

* Имена папок — **строчные, латиница**, ровно как `id` в `manifest.json`.
* `ArtImporter.cs` уже автоматически применяет к любой папке под `Resources/Art/`:
  Type = Sprite, PPU = 256, без сжатия/мип-мапов. Мета-файлы генерирует Unity — в staging их нет.
* Копировать можно по одному набору: отсутствие папки — штатный fallback на `player/<part>`.

## 2. Почему это не ломает скелет и анимацию

| Часть | Холст | Pivot | Куда крепится |
|---|---|---|---|
| torso | 160×208 | 0.50, 0.00 | бёдра в нижней кромке по центру |
| arm_upper | 64×128 | 0.50, 1.00 | плечо сверху по центру |
| arm_lower | 56×112 | 0.50, 1.00 | локоть сверху по центру |
| leg_upper | 72×144 | 0.50, 1.00 | таз сверху по центру |
| leg_lower | 64×128 | 0.50, 1.00 | колено сверху по центру |
| foot | 72×40 | 0.35, 0.70 | ступня (носок вправо) |
| scarf | 320×112 | 0.06, 0.55 | узел у левого края, полотнище вправо |

Пивот задаётся **в коде** (`P` в `Art.cs`), не в импортёре. Так как холсты и точки стыка те же,
`PuppetRig.Animate` (позы, наклоны, шарф) работает как раньше; пропорции из `PuppetRig.cs`
(HipsHeight 0.98, KneeDrop 0.52, ...) менять не нужно.

## 3. Минимальный диф движка (4 файла, без анимаций)

### 3.1 `Core/Art.cs` — загрузка с fallback

```csharp
// новый метод, кэш остаётся прежним (ключ путь|пивот|ppu)
public static Sprite GetCostume(string costumeId, string part, Vector2 pivot)
{
    if (!string.IsNullOrEmpty(costumeId))
    {
        var s = Get("costumes/" + costumeId + "/" + part, pivot);   // null-safe путь
        if (s != Missing) return s;
    }
    return Get("player/" + part, pivot);   // штатный fallback
}
```

Важно не просто вызвать `Get("costumes/...")`, а проверить, что текстура действительно нашлась:
`Art.Get` в случае отсутствия отдаёт `Missing` (белую заглушку). Проверка `s != Missing`
(или отдельный `Art.Exists("costumes/<id>/" + part)`) даёт честный fallback на базовое тело.

### 3.2 `Player/PuppetRig.cs` — один необязательный параметр

```csharp
public static PuppetRig Create(..., bool withScarf = true,
                               string weaponSprite = "player/blade",
                               string costumeId = null)
```

В `Build(...)` заменить литералы `"player/torso"` и т.д. на
`Art.GetCostume(costumeId, "torso", P.Torso)` (и аналогично 6 частей + `scarf`). Всё остальное —
позиции, ротации, сортировка — не трогается.

### 3.3 `Data/EnemyBalance.cs` и `Data/BossBalance.cs`

```csharp
[Header("Костюм")]
public string costumeId = "";   // "" => базовое тело player/*
public bool scarf;              // true только для наборов с плащом/лентой (см. manifest)
```

Плюс значения в `GameBalance.EnsureDefaults` (враги) и `Balance.EnsureDefaults` (боссы):

| Балансовый id | costumeId |
|---|---|
| boss.usher | `boss_usher` |
| boss.richter | `boss_richter` |
| boss.bonnie | `boss_bonnie` |
| boss.shadow | `shadow` |
| foyer.usher / foyer.porter / foyer.guard / foyer.mirror_double | `foyer_usher` / `foyer_porter` / `foyer_guard` / `foyer_mirror` |
| opera.conductor / opera.violinist / opera.chandelier | `opera_conductor` / `opera_violinist` / `opera_chandelier` |
| circus.juggler / circus.strongman / circus.clown | `circus_juggler` / `circus_strongman` / `circus_clown` |

Текущий `EnemyKind` (Grunt/Executioner/Dummy/Guard) мапится на локацию так:
Фойе → `foyer_usher`/`foyer_porter` (по роли), `Guard` c `shield` → `foyer_guard`;
Опера → `opera_violinist` (+ элита `opera_conductor`); Цирк → `circus_juggler`/`circus_clown`,
`Executioner`-аналог → `circus_strongman`. Полная карта — `enemyCostumeMap` в `manifest.json`.

### 3.4 `Enemies/PuppetEnemy.cs`, `Enemies/BossPuppet.cs`

```csharp
rig = PuppetRig.Create(transform, Vector3.zero, Tint, Scale, true, Sorting.Enemy,
                       HeadSprite, HeadScale, data.scarf, WeaponSprite, data.costumeId);
```

Обратите внимание: сейчас оба класса передают `withScarf: false`. Для наборов `shadow`
(и опционально `player`) флаг надо включить — иначе плащ просто не появится.

### 3.5 `Enemies/EnemyFactory` / `LevelBuilder` по локации

`EnemyFactory.Spawn(kind, parent, feet, level)` уже получает `LevelRuntime`, поэтому достаточно
резолвить `costumeId` по `level.Id` (`foyer`/`opera`/`circus`) через таблицу выше; для
`boss.*` это делает `BossPuppet.Configure` из `BossBalance`. Спавн-символы (`a`,`b`,`g`, ...)
остаются прежними — меняется только костюм.

## 4. Тинт (важно)

Костюмы уже покрашены в финальные цвета, поэтому:

* `EnemyBalance.tint`/`BossBalance.tint` для наборов с `costumeId` ставить в белый/почти белый
  (`#FFFFFF`), иначе цвета дважды затемнятся (старые тинты `0.62,0.6,0.66` рассчитаны на
  серый плейсхолдер).
* Поле `Tint` остаётся для вспышек урона (`rig.Flash`) и для настроения локации — это отдельный
  канал, он не мешает.
* `HeadSprite`/`WeaponSprite` не входят в костюм: головы (`player/head*`) и оружие
  (`player/blade`, `baton`) остаются как есть.

## 5. Проверки после копирования в Assets

1. `powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1`
   — `Compile errors: 0`, обе сцены созданы; заодно Unity импортирует 92 PNG и сгенерирует меты.
2. `powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1` — `[PUPPETEERS-SMOKE] PASS`.
3. `powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1` — глазами по скриншотам:
   * Фойе: швейцар (синий мундир + золото, эполеты, ключи), носильщик (кожаный фартук),
     бутафор (стальные наплечники/кираса), зеркальный двойник (фарфорово-стальной, осколки);
   * Опера: дирижёр (тонкий чёрный, высокий воротник), скрипач (коричневый, ремень-смычок),
     люстра (латунные кольца, свечи, сажа);
   * Цирк: жонглёр (полосы, бубенцы), силач (трапеция, леопард), клоун (горох/клетка, рюши);
   * боссы: Кристиан — вино/золото эполеты; Рихтер — чёрный фрак, монокль; Бонни — полосы,
     помпоны; `boss.shadow` — тень (проверить, что плащ включён: `scarf`/`withScarf`).
4. `python Tools\check_art_refs.py` — новые пути динамические (`costumes/<id>/<part>`), поэтому
   скрипт их не увидит; при желании расширить его на `EnemyBalance/BossBalance.costumeId`
   (аналогично `headSprite/weaponSprite` из docs/15): проверять существование
   `Art/costumes/<costumeId>/torso.png` для каждого непустого `costumeId`.
5. Если файл костюма не найден — игра не падает: `Art.GetCostume` вернёт `player/<part>`.

## 6. Риски и мелочи

* **Двойной тинт**: главный риск — забыть обнулить `tint`, костюмы станут грязными.
* **Сортировка плаща**: `scarf` рисуется поверх торса (SortingBase+3), у врагов передняя рука
  (SortingBase+4) перекрывает часть ленты — для `shadow` это ок (летящие лохмотья), но для
  будущих «полноценных плащей» может понадобиться отдельный слой за торсом.
* **Размеры файлов**: 92 PNG, суммарно ~6–8 МБ; импорт Unity добавит ~92 мета-файла.
* **Стиль**: костюмы нарисованы в единой «чернильно-янтарной» палитре проекта; при
  замене отдельных частей на Blender-арт (docs/09) сохранять холст и пивот.
* **Регенерация**: `python Tools/staging/costumes/gen_costumes.py` (все наборы) или
  `... gen_costumes.py <id> ...` (точечно); детерминированные seed'ы.
