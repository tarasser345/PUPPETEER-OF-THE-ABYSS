# ANIMATION_FRAME_SPEC — покадровые анимации героя (Batch 3)

Дата: 2026-12-14 · task-10 (body-rig-engineer) · Статус: **контракт зафиксирован, runtime готов** (`PuppetRig.cs`); PNG-секвенции ещё не поставлены.
Зона записи: `Assets/Game/Scripts/Player/PuppetRig.cs`, этот файл. Unity в task-10 не запускался (Roslyn-проверка).

## 0. TL;DR

- Папка: `Assets/Game/Resources/Art/characters/<characterId>/anim/` (для героя — `characters/player/anim/`).
- Имена: `<clip>_<NN>.png`, `NN` — ровно две цифры, с `00`, подряд, без пропусков. Клипы: `idle`, `run`, `jump`, `dash`, `attack`, `hit`, `death` (один `attack` на Light/Heavy/Parry/Ranged/Charge; никаких `attack_light/heavy`).
- Ожидаемые счётчики героя: `idle` 4 (00–03), `run` 6 (00–05), `jump` 4 (00–03), `dash` 3 (00–02), `attack` 5 (00–04), `hit` 2 (00–01), `death` 5 (00–04). Код принимает и другое число кадров (1..24, скан до первого пропуска).
- Приоритет: **anim-клип > poses > body.png**. Любой клип опционален: нет кадров клипа — для этого состояния работает ровно прежний pose/body-путь.
- Без anim-файлов `PuppetRig` ведёт себя 1:1 как до task-10 (проверено по коду и 60fps-симуляцией).
- Кадры — как poses: trimmed bbox, переменный холст, **нулевая покадровая нормализация**, `P.BodyFoot = (0.5, 0)` (низ по центру), та же пиксельная шкала, что `body.png`/poses (idle ≈ 900 px = 1.0).
- Тайминги: `idle` 12 FPS (loop), `run` 12 FPS (loop), `jump` 12, `dash` 15, `hit` 12, `death` 12 (one-shot + удержание последнего кадра). `attack` — **не по таймеру**, а по `ActionPhase`: 5 кадров = 00–01 замах, 02 удар (активный кадр), 03 проводка, 04 возврат.
- QA: `HasBodyAnim`, `CurrentClip`, `CurrentFrame`, `CurrentPose`, `HasBodyPoses` (подробно §8).

## 1. Путь, имена, счётчики

```
Assets/Game/Resources/Art/characters/<characterId>/anim/<clip>_<NN>.png
```

| clip | файлы (герой) | кадров | режим | FPS | семантика кадров |
|---|---|---:|---|---:|---|
| `idle` | `idle_00..03.png` | 4 | loop | 12 | стойка/дыхание, бесшовный цикл 0.333 c |
| `run` | `run_00..05.png` | 6 | loop | 12 | цикл бега, 0.5 c; 00 — контакт/шаг, 01–05 — перенос/проход |
| `jump` | `jump_00..03.png` | 4 | one-shot, hold last | 12 | jump_00–01 (отрыв/апекс) + fall_00–01 → `jump_02–03` (падение); 03 удерживается в воздухе |
| `dash` | `dash_00..02.png` | 3 | one-shot, hold last | 15 | уклонение/рывок; 02 удерживается до конца Dodge (0.36 c) |
| `attack` | `attack_00..04.png` | 5 | one-shot, phase-synced | по `ActionPhase` | 00–01 замах; **02 удар/активный кадр**; 03 проводка; 04 возврат |
| `hit` | `hit_00..01.png` | 2 | one-shot, hold last | 12 | 00 удар/вспышка, 01 откидывание (держится до конца Hurt/Stagger) |
| `death` | `death_00..04.png` | 5 | one-shot, hold last | 12 | 00 удар → 04 финальная поза (ниже роста); 04 удерживается |

- `NN` — строго две цифры (`_00`, `_01`, …), не `_1`/`_001`.
- Нумерация непрерывная с `00`; загрузчик читает `_00`, `_01`, … до первого отсутствующего (максимум `MaxAnimFrames = 24`). Дырки не допускаются; лишние файлы после первого пропуска игнорируются.
- Один clip — одна последовательность на персонажа. Смешивать размеры холста внутри клипа можно (bbox), но пиксельная шкала должна быть общей.
- `.meta`: Unity сгенерирует при импорте; `Art.Get` грузит `Texture2D` и сам создаёт `Sprite` (PPU 256, pivot `P.BodyFoot`), поэтому pivot в `.meta` не важен. Импорт: RGBA PNG с альфой, `textureType = Sprite`, Bilinear, без mipmap'ов, `alphaIsTransparency = 1`, без компрессии (как `body.png`).
- Тот же код работает для любого `characterId`, не только `player`; для остальных 23 персонажей anim-папок нет → прежний pose/body путь.

## 2. Формат кадра (геометрия и якорь)

- **Холст = обрезка по bbox альфы** (как poses): ширина переменная (дуга `attack_strike` шире), высота переменная (`dash`/`death` ниже). Не добивать до квадрата/900 px, не добавлять поля.
- Фон полностью прозрачный (RGBA, alpha=0 вне персонажа). Персонаж смотрит **вправо** (+X). Никаких подписей, сеток, пола, рамок, зелёного фона.
- **Anchor: `P.BodyFoot = (0.5, 0)`** — низ по центру холста. Нижняя кромка ступней — на нижней кромке (прозрачный зазор ≤ 2–3 px; сейчас у poses 2 px).
- Горизонталь: центрировать по центру масс нижней полосы (7% высоты) — тот же `centered()` из `prepare_hero_poses.py`. Это ставит опорную точку ног в `x = 0.5` холста; широкие дуги/плащ могут выступать вбок.
- **Масштаб: та же пиксельная шкала, что `body.png`/poses** (эталон: высота `idle` ≈ 900 px; 900 px = 2.4 мира при `BodyHeightFor(player)=2.4`). `bodyNorm` берётся ОДИН РАЗ от `body.png` и применяется ко всем кадрам: **не нормализовать каждый кадр**. Поэтому `death`/`dash` ниже, `attack_strike` шире; высота кадра может быть разной (≈500–1000 px).
- PPU 256 задаётся в `Art.Get`, не в PNG. Оружие/шарф/дуга не должны обрезаться краем.
- Рекомендации: ширина ≤ ~2000 px (`attack_strike` 1820 — ок), прозрачные поля 0–2 px, толщина линии/контраст как у poses, PNG 8-bit RGBA.

## 3. Приоритет и fallback

Для каждого состояния по порядку:
1. **anim-клип**: если для выбранного клипа есть ≥ 1 загруженный кадр → играем кадры; pose-выбор в этом кадре не выполняется.
2. иначе **poses** (`Task-5`): `SelectBodyPose` → `PoseFor` (idle, run1, run2, jump, attack_windup, attack_strike, hit, death; цепочки fallback poses не менялись).
3. иначе **`body.png`** + прежняя процедурная анимация.

- Нет anim-папки вовсе → `HasBodyAnim == false` → код идёт ровно прежним путём (это и означает «без anim всё как сейчас»).
- Смешанный случай (напр. есть `idle/run`, нет `attack`): `idle/run` — кадры; `attack` — poses (`attack_windup`/`attack_strike`); `hit` без клипа — pose `hit`; и т.д. Каждый клип независим.
- Отсутствующий файл — не ошибка: `Art.Get` → `Art.Missing` → `null`, молча пропускаем; кадр клипа ищется только с `_00` подряд.
- При отсутствии anim-клипа `CurrentClip == ""`, `CurrentFrame == -1`, `CurrentPose` — прежний pose-ключ/`body`.

## 4. State → clip (маппинг)

| Состояние (PuppetRig) | клип |
|---|---|
| `Dead` (bool) или `Action == Dead` | `death` |
| `Action == Dodge` (Dodge, Slide, Boss Dash) | `dash` |
| `Action == Light`, `Heavy`, `Parry`, `Ranged`, `Charge` | `attack` |
| `Action == Hurt`, `Stagger` | `hit` |
| `WallSlide` (в воздухе у стены) | `jump` |
| `!Grounded` | `jump` |
| grounded и `Speed01 > 0.06` | `run` |
| иначе | `idle` |

Примечания: `Heal` использует `Action=Parry` (→ attack); `DownAttack` — `Heavy` (→ attack, кадр 02); `Slide` — `Dodge` (→ dash); у боссов `Broken`/`Intermission` — `Stagger` (→ hit), `Dash` — `Dodge` (→ dash).

## 5. Тайминги: timer-клипы (idle, run, jump, dash, hit, death)

- `animTime` — время с момента смены клипа (при смене клипа сбрасывается в 0; на первом кадре показывается кадр 00).
- **loop** (`idle`, `run`): `frame = floor(animTime * fps) % N`.
- **one-shot** (`jump`, `dash`, `hit`, `death`): `frame = min(N - 1, floor(animTime * fps))` — последний кадр удерживается до смены состояния.
- FPS: `idle` 12, `run` 12, `jump` 12, `dash` 15, `hit` 12, `death` 12 (все в диапазоне 12–15; см. §5a о сверке с art-inventory).
- Кадры переключаются снапом (без интерполяции/кроссфейда).

Примерные таймлайны при 60 fps (смена кадра по границам `animTime*fps`):

| клип | таймлайн |
|---|---|
| idle (цикл 0.333 c) | 00 0–.08 · 01 .08–.17 · 02 .17–.27 · 03 .27–.33 · 00 .33–… |
| run (цикл 0.5 c) | 00 0–.08 · 01 .08–.17 · 02 .17–.25 · 03 .25–.33 · 04 .33–.42 · 05 .42–.50 · 00 .50–… |
| jump (air .45 c) | 00 0–.08 · 01 .08–.17 · 02 .17–.27 · 03 .27+ (до приземления) |
| dash (Dodge .36 c) | 00 0–.07 · 01 .07–.13 · 02 .13+ (до конца) |
| hit (Hurt .30 c) | 00 0–.08 · 01 .08+ (до конца) |
| death | 00 0–.08 · 01 .08–.17 · 02 .17–.27 · 03 .27–.33 · 04 .33+ (до FadeOut) |

Для Stagger (длинный, 1.7 c и т.п.) `hit_01` просто удерживается; для Intermission босса — тоже.

## 5a. Сверка с Batch 3 prompt pack (art-inventory)

| клип | art-inventory (сырой лист) | runtime канон (этот спек) | примечание |
|---|---|---|---|
| idle | 4 (2×2) @6 fps loop | 4, 12 FPS loop | 12 — нижняя граница требования lead «12–15 FPS»; 4 кадра = 0.333 c |
| run | 6 (3×2) @12 fps loop | 6, 12 FPS loop | совпадает |
| jump/fall | 4 (2×2: jump_00, jump_01, fall_00, fall_01) @10 fps hold | 4 → `jump_00..03` = jump_00, jump_01, fall_00→jump_02, fall_01→jump_03; 12 FPS one-shot hold | отдельного клипа `fall` НЕТ; порядок кадров сохраняется |
| dash | 3 (3×1) @15 fps hold | 3, 15 FPS one-shot hold | совпадает |
| attack | 5 (3+2) @12 fps / по прогрессу (0–20 windup, 20–45 lunge, 45–70 peak, 70–85 follow, 85–100 recover) | 5, **по ActionPhase** (не по таймеру): 00–01 замах, **02 удар**, 03 проводка, 04 возврат | пороги — §6; прогресс-бакеты art-inventory — ориентир для промпта, но runtime привязан к активному окну героя (Light active ≈ .21–.47) |
| hit | 2 (2×1) @12 fps | 2, 12 FPS one-shot hold | совпадает |
| death | 5 (3+2) @8 fps hold | 5, 12 FPS one-shot hold | 12 — нижняя граница lead «12–15 FPS»; 5 кадров = 0.417 c |

**Итог сверки:** (a) новый клип `fall` не вводим — jump+fall упаковываются в `jump_00..03` (порядок: jump_00, jump_01, fall_00→jump_02, fall_01→jump_03); (b) канон FPS — колонка «runtime канон»: idle 12, run 12, jump 12, dash 15, hit 12, death 12; attack — phase-synced. Значения art-inventory 6/8/10 fps ниже обязательного диапазона 12–15 из task-10 — они остаются авторским намерением для промпта, но runtime играет с 12. Если lead разрешит 6/8/10 — правится одна функция `ClipFps` (+ таблица §5).

**Важно для промпта attack:** 00–01 = замах, **02 = удар/выпад** (попадает в активное окно), 03 = проводка/пик, 04 = возврат. «Lunge»-кадр — это 02, отдельного кадра под lunge в контракте нет.

## 6. Attack: фазосинхронный клип (5 кадров)

Клип `attack` — **one-shot, синхронизированный с `ActionPhase` (`p = clamp01(ActionPhase)`)**, а не с таймером. Кадр:
`idx = floor(clamp01(stage) * N)`; при `N = 5`: stage `.4 → 02`, `.6 → 03`, `.8 → 04`.

| кадр | роль |
|---|---|
| 00 | старт замаха |
| 01 | конец замаха / пик телеграфа |
| 02 | **УДАР** — активный кадр (hit window) |
| 03 | проводка (follow-through) |
| 04 | возврат / recovery |

`stage(p)` по действиям:

| Action | stage(p) | комментарий |
|---|---|---|
| `Light` | p<.21: `.40*p/.21`; p<.47: `.40+.20*(p-.21)/.26`; p<.68: `.60+.20*(p-.47)/.21`; иначе `.80+.20*(p-.68)/.32` | Кадр 02 при p∈[.21,.47). GameBalance: windup/active/recovery = (.06/.09/.17, total .32), (.07/.09/.17, .33), (.12/.11/.27, .50) → активное окно ≈ .19–.24…46–.49. |
| `Ranged` | p<.42: `.40*p/.42`; p<.68: `.40+.20*(p-.42)/.26`; p<.88: `.60+.20*(p-.68)/.20`; иначе `.80+.20*(p-.88)/.12` | Выстрел на p=.55 (`rangedCastTime*0.55`) → кадр 02 (p .42–.68). |
| `Parry` (+ `Heal`) | p<.05: `.20*p/.05`; p<.20: `.20+.20*(p-.05)/.15`; p<.50: `.40+.20*(p-.20)/.30`; p<.72: `.60+.20*(p-.50)/.22`; иначе `.80+.20*(p-.72)/.28` | Парри-окно .02–.21 c из .44 → p .045–.477; кадр 02 при p .20–.50 (≈ .09–.22 c) накрывает окно. |
| `Charge` (враги) | `.38*p` | только 00–01: замах не доходит до удара раньше времени. |
| `Heavy` | p≥.995 → `.50`; растущая фаза → `.38*p`; первый кадр нового Heavy (не после Charge, p<.45) → `.38*p`; p≥.66 → `.90`; иначе `.50` | Босс Windup (растёт 0→1) → 00–01; Босс Strike (p=1) → 02; враг Strike (p=.15 после Charge) → 02; враг Recover (p=.75) → 04; игрок DownAttack (p=.5) → 02. |

Примерные таймлайны (60 fps):

| действие | кадры |
|---|---|
| Light combo1 (.32 c, active .06–.15) | 00 0–.05 · 01 .05–.08 · **02 .08–.17** · 03 .17–.23 · 04 .23–.35 |
| Light combo3 (.50 c, active .12–.23) | 00 0–.07 · 01 .07–.12 · **02 .12–.25** · 03 .25–.35 · 04 .35–.53 |
| Ranged (.35 c, выстрел .1925) | 00 0–.08 · 01 .08–.15 · **02 .15–.25** · 03 .25–.32 · 04 .32–.38 |
| Parry (.44 c, окно .02–.21) | 00 0–.02 · 01 .02–.09 · **02 .09–.22** · 03 .22–.32 · 04 .32–.45 |
| Enemy: Charge .6 → Strike .14 → Recover .6 | 00 0–.32 · 01 .32–.60 · **02 .60–.75** · 04 .75–1.35 |
| Boss: Windup .8 → Strike .2 | 00 0–.43 · 01 .43–.80 · **02 .80–1.00** |

Код обобщён на любое `N` (1..24): `stage*N`; для `N=5` контракт точен. При `N<5` промежуточные кадры могут совпасть (напр. 02–03), при `N>5` — растянутся пропорционально.

## 7. Процедурная анимация поверх кадров

- `bodyNorm`, `bodyRenderer`, `SetTint`/`Flash`/`Squash` — без изменений; anim подменяет только `bodyRenderer.sprite` (тот же рендерер → тинт/флеш/затухание работают).
- Процедурные `curBodyTilt/Lunge/Bob/Roll`, `squash`, `dodgeLift`, `runPhase`, `idlePhase` — остаются, как в task-5: idle breath, run bob/lunge, attack windup→lunge/tilt, hurt recoil, jump tilt и т.д.
- **Исключение 1 — Dead**: если есть death-поза ИЛИ death-клип, старый процедурный завал (`tilt 78°`, `bob −0.52`, `lunge −.08`) отключён — финальную позу рисует арт (иначе он уходит под пол). Если смерти-арта нет — прежний завал. Death-логика task-5 не изменена.
- **Исключение 2 — Dodge**: если для персонажа есть `dash`-клип, процедурный кувырок 360° и `dodgeLift` отключены (кадры dash сами показывают уклонение); если `dash`-клипа нет — прежний roll + pose `idle`.
- Остальные состояния — процедурные наклоны/выпады/покачивания сохраняются полностью.

## 8. QA API (`PuppetRig`)

| свойство | тип | смысл |
|---|---|---|
| `HasBodyAnim` | bool | загружен ли у персонажа хоть один anim-клип |
| `CurrentClip` | string | `"idle"\|"run"\|"jump"\|"dash"\|"attack"\|"hit"\|"death"`; `""` — играет pose/body |
| `CurrentFrame` | int | индекс кадра в `CurrentClip` (0-based); `-1` — кадр не из anim |
| `CurrentPose` | string | как раньше: `idle`, `run1`, `run2`, `jump`, `attack_windup`, `attack_strike`, `hit`, `death`, `body`; `""` — когда играет anim-клип |
| `HasBodyPoses` | bool | как раньше (любая pose-картинка загружена) |
| `BodyMode`, `CharacterId` | — | без изменений |

Ориентиры для смоука (герой, когда anim уже лежит):
- покой: `HasBodyAnim == true`, `CurrentClip == "idle"`, `CurrentFrame` ∈ 0..3 и меняется по времени, `CurrentPose == ""`;
- Light: в активный момент (p≈.21–.47) `CurrentClip == "attack"` и `CurrentFrame == 2`; `CurrentPose == ""`;
- смерть: `CurrentClip == "death"`, `CurrentFrame` доходит до 4 и стабилен;
- не-герой: `HasBodyAnim == false`, `CurrentClip == ""`, `CurrentFrame == -1`, `CurrentPose` — прежний pose-выбор.

## 9. Чек-лист приёмки (для verify_batch3 / QA)

1. Файлы героя: `characters/player/anim/{idle_00..03,run_00..05,jump_00..03,dash_00..02,attack_00..04,hit_00..01,death_00..04}.png` — ровно 4/6/4/3/5/2/5, NN две цифры, подряд с 00, без пропусков.
2. Кадры: RGBA с прозрачным фоном; bottom gap ≤ 2–3 px; низ по центру (центр масс нижней полосы ≈ середина холста ±несколько px); высота `idle_00` ≈ 900 px; нет зелёного/непрозрачного фона, нет подписей; лицом вправо.
3. Runtime без anim: поведение 1:1 как в task-5 (poses/body; CurrentClip="", CurrentFrame=-1, HasBodyAnim=false).
4. Runtime с anim: idle loop; run loop; Light — кадр 02 в активном окне; Ranged — 02 на выстреле; Hurt/Stagger — hit; Death — до 04 и держится; Dodge — dash-кадры без 360°-roll; Dead без процедурного завала; тинт/флеш/сквош на кадре видны.
5. Смешанный fallback: временно убрать `anim/attack_*` → attack идёт через poses/body, остальное — кадрами; убрать всю anim → как task-5.

## 10. Что НЕ менять

- Не менять `bodyNorm`/`BodyHeightFor`, hitbox/scale/баланс; pose-файлы и pose-маппинг не трогать; не менять `PlayerController`/`PuppetEnemy`/`BossPuppet`/`Art.cs`; Unity в рамках task-10 не запускать.
- Не менять существующие имена poses (`idle, run1, run2, jump, attack_windup, attack_strike, hit, death`) — это отдельный fallback-слой.

## 11. Файлы

- Runtime: `Assets/Game/Scripts/Player/PuppetRig.cs` — `LoadBodyAnimations`, `LoadAnimClip`, `ClipFrames`, `ClipKey`, `ClipFps`, `SelectBodyClip`, `AttackStage`, `AttackFrameIndex`, блок выбора кадра в `AnimateBody` (после state-ветки, перед pose-fallback).
- Контракт: этот файл (`Tools/art_redesign/ANIMATION_FRAME_SPEC.md`).
- Подготовка кадров: `prepare_hero_poses.py` (poses; `centered()` — тот же подход для anim), `prepare_batch3.py` (integration-planner, task-9).
