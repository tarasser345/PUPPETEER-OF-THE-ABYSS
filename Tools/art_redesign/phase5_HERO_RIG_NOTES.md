# Phase 5A — PuppetRig: нормализация масштаба hero anim + rim-light (task-17)

Дата: 2026-12-16 · автор: body-rig-engineer · зона: `Assets/Game/Scripts/Player/PuppetRig.cs` + `Tools/art_redesign/phase5_*`
Статус: **код готов, compile_check PASS (0 errors)**; Unity не запускался — визуал/скриншоты за лидом.

## 0. TL;DR

- **P0 Gemini «скачет масштаб 29 кадров героя»**: добавлена таблица `HeroAnimScale` (29 коэффициентов) в `PuppetRig.cs`; в `AnimateBody` масштаб рендерера = `bodyNorm * k(frame)` (пивот `P.BodyFoot` — ступни на месте). `hit` 1586→940 / 1528→793 px, `dash` 1016–1155→726–811 px; `run/jump/attack` подтянуты на 1–10% к одной шкале; `idle_00` — эталон; `death_*` не тронуты (намеренное оседание).
- **P0 Gemini «выраженный контровой свет»**: в body-режиме (hero + enemies + bosses) у `bodyRenderer` появились **4 золотистых аддитивных дубля** (rim-light) позади него — `BuildRimLight`/`SyncRimLight`; синхронизируются sprite/localScale/localPosition/alpha каждый кадр; не перекрашиваются SetTint/Flash; гаснут вместе с FadeOut.
- **Before/after лист**: `Tools/art_redesign/preview/phase5_hero_scale_sheet.jpg`.
- **Модель rim-light** (PIL, не скриншот): `Tools/art_redesign/preview/phase5_hero_rim_preview.jpg`.
- **Данные/скрипты**: `phase5_hero_scale.py` (замер + manifest + лист, сверяет таблицу с C#), `phase5_hero_scale_manifest.json`, `phase5_hero_rim_preview.py`.
- **Compile check**: `powershell -ExecutionPolicy Bypass -File Tools/staging/act3/compile_check.ps1` → `[compile] PASS - 0 errors (runtime + editor)` (2 старых warning: `PlayerController.AttackDef.Heavy` CS0649, `TrainingDummy.life` CS0414).
- **Позовый аудит боссов/врагов (опц.)**: разброс высот — это позы (наклон/выпад), не дрейф масштаба; все `idle` = height(body.png) ±1 px; у всех 24 персонажей run −3…−14%, jump −13…+2%, attack_windup −8…+6%, attack_strike −2…−18%, hit −11…0% — согласовано; аномалия только `chandelier` (attack_windup −39%, hit −27% — другая анатомия). **Не критично, нормализация poses не нужна.**

## 1. Диагноз (числа до правки)

Alpha-bbox высоты 29 кадров (`characters/player/anim`, alpha>30, px):

| clip | до | после | k (мин–макс) |
|---|---|---|---|
| idle | 897–927 | 869–908 | 0.964–1.000 |
| run | 770–868 | 727–780 | 0.899–0.950 |
| jump | 828–924 | 821–937 | 0.990–1.015 |
| dash | 1016–1155 | 726–811 | 0.702–0.715 |
| attack | 753–897 | 735–841 | 0.926–0.977 |
| hit | **1528–1586** | **793–940** | 0.519–0.593 |
| death | 398–863 | 398–863 (не тронут) | 1.000 |

Опорные высоты pose-листа героя (для калибровки): idle 899, run1 792, run2 777, jump 827, attack_windup 824, attack_strike 760, hit 859, death 592. Т.е. `run/jump/attack` в принципе в той же шкале (разница — наклон/присед/выпад), а `hit` (~1.7–1.8×) и `dash` (~1.25–1.4×) нарисованы крупнее. `death` — падение (398–863) — по ТЗ не нормализуем.

## 2. Метод нормализации

- **Landmark = светлая маска-лицо** (pale, low-sat: alpha>128, min(R,G,B)>140, max−min<75; компоненты ≥250 px; берём самые верхние компактные компоненты (ширина ≤24% ширины alpha-bbox) и объединяем перекрывающиеся в кластер головы).
- `A(idle_00) = 4267 px²` (bbox 79×118). `k(frame) = round(sqrt(A(idle_00) / A(frame)), 3)`.
- Почему площадь маски, а не bbox-высота: площадь мало зависит от наклона/поворота головы, а высота силуэта меняется от позы (выпад/присед) — по высоте нельзя отличить «крупно нарисовано» от «наклонился».
- `idle_00` — эталон (k=1.000). `death_*` — k=1.0 (намеренное оседание/падение). Прочие `characterId` и pose/body-fallback — k=1.0.
- Таблица (индекс = `(int)AnimClip`: None, Idle, Run, Jump, Dash, Attack, Hit, Death):

```csharp
idle   [1.000, 0.999, 0.969, 0.964]
run    [0.928, 0.944, 0.928, 0.899, 0.937, 0.950]
jump   [0.990, 0.991, 1.015, 1.014]
dash   [0.715, 0.710, 0.702]
attack [0.926, 0.938, 0.976, 0.977, 0.971]
hit    [0.593, 0.519]
death  [1.000, 1.000, 1.000, 1.000, 1.000]
```

- **Применение** (`AnimateBody`): `bodyRenderer.transform.localScale = (bodyNorm*k*(1+squash*.35), bodyNorm*k*(1−squash*.35), 1)`. Sprite pivot = `P.BodyFoot=(0.5,0)` → масштабирование идёт от ступней: foot anchor/root не смещается; `bodyNorm` (от body.png) не менялся; номера кадров/ActionPhase/`AttackFrameIndex` не менялись; frameScale=1 для pose/body-fallback.
- **Новый QA-хук**: `public float CurrentFrameScale` (1 — база/поза; иначе k кадра). `HasRimLight` — см. §3.
- `AnimFrameScale()` защищён от несовпадения длины (frame вне таблицы → 1.0); таблица привязана к текущим 29 кадрам (`CharacterId == "player"`). Если anim перегенерируют — запустить `phase5_hero_scale.py` (он сверяет таблицу с C# и печатает MISMATCH при расхождении).

## 3. Rim-light (body-режим: hero + enemies + bosses)

- В `TryBuildBody()` (после bodyRenderer) вызывается `BuildRimLight()`: **4 SpriteRenderer-дубля** `RimLight0..3` под `Pivot`, `sortingOrder = SortingBase − 1` (позади тела), материал `Art.AdditiveMaterial()`, цвет `(1.00, 0.88, 0.62, 0.62)` (тёплое золото).
- Смещения: `±(0.045, 0.045)` в локальных юнитах Pivot, домножаются на `BodyHeightFor(id)/2.4` (у боссов крупнее пропорционально росту). Для героя root-scale 1.12 (HeroReadability.VisualScale) → фактически ~0.050 мира.
- Каждый LateUpdate (в `AnimateBody`, после установки спрайта/масштаба) `SyncRimLight()` копирует: `sprite`, `localScale`, `localPosition = bodyRenderer.localPosition + offset`, `color.a = RimLightColor.a * bodyRenderer.color.a` (альфа тела — чтобы FadeOut врагов/боссов гасил и контур).
- **Не ломает тинт/флеш**: `CacheRenderers()` фильтрует rim-дубли из `renderers` → `SetTint/Flash/ApplyColors` их не перекрашивают (остаются золотыми). `PuppetEnemy/BossPuppet` свой `renderers` (GetComponentsInChildren) по-прежнему включают rim — их FadeOut меняет alpha, а `SyncRimLight` её пропорционально повторяет.
- Работает и для pose-fallback (копируется текущий спрайт позы), и для anim-кадров (включая frameScale). Частичный (parts) rig — без rim-дублей, как раньше.
- Стоимость: +4 SpriteRenderer на body-риг (≈ +4 draw call на персонажа; на уровень ~7–16 врагов/боссов + герой). Аллокаций в кадре нет (только присвоения полей).
- Тюнинг: константы `RimLightOffset` (0.045) и `RimLightColor` (alpha 0.62) — в `PuppetRig.cs` (строки 116–117). Если на скриншотах ярко/слабо — менять alpha (напр. 0.45…0.75), offset (0.03…0.06); если нужно совсем выключить — `HasRimLight`/не создавать (см. `BuildRimLight`).
- **Важно**: `HeroReadabilityAura` (Phase 5B) тоже на `Sorting.Player − 1` (39) — тот же order, что rim; оба позади тела (порядок между ними не критичен).

## 4. Before/after лист

`Tools/art_redesign/preview/phase5_hero_scale_sheet.jpg` — 7 клипов × 2 блока (BEFORE: текущий runtime k=1.0 / AFTER: bodyNorm×k), 29 кадров; зелёная пунктирная линия — высота idle_00 (900 px = 2.4 мира), подписи — alpha-height до/после; в футере — все k. Масштаб листа 40 px/мир-юнит.

Как перегенерировать: `python Tools/art_redesign/phase5_hero_scale.py` → таблица, manifest, лист; проверяет `PuppetRig.HeroAnimScale == measurement`.

## 5. Проверка / совместимость

- `compile_check.ps1` → PASS, 0 errors (runtime + editor), предупреждения только старые (2).
- `phase5_hero_scale.py` → `PuppetRig.HeroAnimScale matches measurement: OK`; `BEFORE alpha-height 398..1586` → `AFTER (без death) 726..940`.
- Изменения только в `PuppetRig.cs` (+163/−2); PNG/другие скрипты не тронуты; `AttackFrameIndex`, `ClipFps`, `SelectBodyClip`, `SelectBodyPose`, death-логика — без изменений.
- После `frameScale` масштаб применяется ДО `SyncRimLight` (дубли совпадают), squash остаётся (перемножается).
- Риски/что смотреть лиду: (1) сила/оттенок rim на светлых фонах (foyer/opera) — при необходимости поправить константы; (2) если `hit_00` после k=.593 всё ещё кажется крупнее `hit_01` — это разница пропорций исходного арта (маска hit_00 шире на 1.66×, hit_01 1.89× по площади → k выравнивает площадь маски; высоты 940 vs 793); (3) frameScale для idle_02/03 (−3%) — эффект замера маски (дыхание), визуально микроправка.
- Unity не запускался (по ТЗ); визуальную приёмку (скриншоты 01–30, hit в бою, контур на тёмном/светлом фоне) делает лид.

## 6. Опциональный аудит pose-высот боссов/врагов

Скрипт-замер: alpha-height pose-листов всех 24 `characterId` (`characters/<id>/poses/*.png`) относительно `idle` (у всех `idle` = height `body.png` ±1 px: 896–899).

| поза | разброс относительно idle (24 персонажа) |
|---|---|
| run1/run2 | −3…−14% |
| jump | −13…+2% |
| attack_windup | −8…+6% |
| attack_strike | −2…−18% |
| hit | −11…0% |
| death | −22…−45% (намеренно) |

- **Это не дрейф масштаба**, а позы: run — присед/наклон, attack_strike — широкий выпад (ниже), attack_windup — замах; одинаковые позы у разных персонажей согласованы в пределах ~±2–3% (например idle/body — 0–1%).
- Единственный заметный выброс — `chandelier`: attack_windup −39%, hit −27% (у него анатомия люстры, а не человека) — некритично, нормализация poses не требуется.
- **Вердикт: не критично, pose-листы нормализовать не нужно.**

## 7. Файлы

| файл | что |
|---|---|
| `Assets/Game/Scripts/Player/PuppetRig.cs` | `HeroAnimScale` (стр. 101), `RimLightOffset/RimLightColor` (116–117), `CurrentFrameScale`/`HasRimLight` (122–125), `AnimFrameScale` (638), `BuildRimLight` (661), `SyncRimLight` (696), фильтр `CacheRenderers` (760), `frameScale` в `AnimateBody` (1167, 1328, 1390+) |
| `Tools/art_redesign/phase5_hero_scale.py` | замер, k, manifest, before/after лист, сверка с C# |
| `Tools/art_redesign/phase5_hero_scale_manifest.json` | 29 кадров: canvas/bbox/head area/k/h before→after |
| `Tools/art_redesign/preview/phase5_hero_scale_sheet.jpg` | **before/after контакт-лист** |
| `Tools/art_redesign/phase5_hero_rim_preview.py` | PIL-модель rim-light (не Unity) |
| `Tools/art_redesign/preview/phase5_hero_rim_preview.jpg` | превью rim-light в игровом масштабе 66 px/мир |
| `Tools/art_redesign/phase5_HERO_RIG_NOTES.md` | этот отчёт |
