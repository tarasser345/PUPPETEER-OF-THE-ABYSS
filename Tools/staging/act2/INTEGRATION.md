# Акт II — интеграция арт-пакета

Пакет `Tools/staging/act2/` — staging: PNG уже готовы, но в `Assets/` намеренно
ничего не скопировано. Ниже — минимальный путь в игру. Код игры не менялся.

## 1. Куда копировать

```
Tools/staging/act2/costumes/<id>/*.png
    → Assets/Game/Resources/Art/costumes/<id>/*.png
Tools/staging/act2/heads/head_*.png
    → Assets/Game/Resources/Art/heads/head_*.png
Tools/staging/act2/weapons/weapon_*.png
    → Assets/Game/Resources/Art/weapons/weapon_*.png
Tools/staging/act2/env/painted_workshop.png
    → Assets/Game/Resources/Art/env/painted_workshop.png
Tools/staging/act2/props/*.png
    → Assets/Game/Resources/Art/env/  (декор перед painted-фоном)
```

Имена папок/файлов — строчная латиница, ровно как `id` в `manifest.json`.
`ArtImporter.cs` сам поставит Sprite, PPU 256, без сжатия и мип-мапов;
пивоты задаются в рантайме через `Art.Get(path, pivot)` и должны совпадать с
таблицей `engineContract.pivots`.

## 2. Поля данных

Костюмы (как уже сделано для акта I — `PuppetCostume`/`PuppetRig`):

| Персонаж | costumeId | headSprite | headScale | weaponSprite | withScarf | tint |
|---|---|---|---|---|---|---|
| Кукловод/Мастер (boss.puppeteer) | `boss_puppeteer` | `heads/head_puppeteer` | 1.18 | `weapons/weapon_needle` | **true** | белый |
| Подмастерье (enemy.apprentice) | `workshop_apprentice` | `heads/head_apprentice` | 1.02 | `weapons/weapon_hammer` | false | белый |
| Незаконченная кукла (enemy.doll) | `workshop_doll` | `heads/head_doll` | 1.00 | — (или `weapons/weapon_scissors`) | false | белый |

`BossBalance`/`EnemyBalance`: поля `costumeId`, `headSprite`, `headScale`,
`weaponSprite` уже существуют (см. `docs/18`, `docs/20`). Достаточно добавить
значения в `EnsureDefaults` и новый `bossId = "boss.puppeteer"`.

`PuppetCostume`: добавить константы `BossPuppeteer`, `WorkshopApprentice`,
`WorkshopDoll`; в `ForBoss` — `case "boss.puppeteer": return BossPuppeteer;`,
в `ForEnemy` — `EnemyKind.Apprentice → workshop_apprentice`,
`EnemyKind.Doll → workshop_doll`. `FallbackTint` можно не расширять: PNG готовы и
грузятся через `PuppetCostume.Exists`.

`PuppetRig.ResolvePart` уже грузит квалифицированные пути (`heads/...`,
`weapons/...`) напрямую — отдельный фикс из `heads/INTEGRATION.md` не нужен,
он уже применён в коде.

## 3. Новые виды

В бестиарии (docs/15) видов для мастерской пока нет. Черновик данных:

- `EnemyKind.Apprentice` — Подмастерье: молоток, средний враг, парируемый замах;
- `EnemyKind.Doll` — незаконченная кукла: без оружия, быстрая, «нити» как слабые
  точки (визуально: `head_doll` + `workshop_doll`);
- `EnemyKind.Scissors` — ножницы-клешня (опционально): `weapons/weapon_scissors`;
- `boss.puppeteer` — Кукловод/Мастер: `boss_puppeteer` + `head_puppeteer` +
  `weapons/weapon_needle`, шарф-нити включены; вторая фаза может взять
  `weapons/weapon_scissors`.

Спавн-символы и LDtk менять не обязательно, пока виды не заведены в коде.

## 4. Задник и декор

- `env/painted_workshop` — грузить как `Art.Get("env/painted_workshop", P.Center, 64f)`.
  **Внимание:** `ParallaxBackdrop` акта I для painted-фонов делает
  `Art.SetTiled(sr, new Vector2(w, h))`, где `h` ≈ высота уровня (десятки юнитов).
  Спрайт 1024×512 при PPU 64 — это 16×8 юнитов; если подставить его в тот же код,
  текстура повторится по вертикали ~2.5 раза. Варианты: (а) задать
  `Art.SetTiled(sr, new Vector2(w, 8f))` и поставить задник по нижней кромке
  уровня; (б) оставить Simple-режим и растянуть на высоту камеры; (в) при
  необходимости сделать 1024×1024-вариант (генератор `act2_env.py` правится одной
  константой `ENV_SIZE`).
- `props/prop_gear` — декорация на стене/верстаке, вращать по Z;
  `props/prop_puppet_hanging` — подвес в верхней части комнаты, качать вокруг
  верхнего пивота `(0.5, 0)`.

## 5. Проверка после копирования

1. `powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1` — 0 ошибок,
   Unity импортирует новые PNG и сгенерирует меты.
2. `powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1` — смоук PASS.
3. `powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1` — глазами:
   у Кукловода цилиндр/ключ/нити и игла, у Подмастерья очки/фартук/молоток,
   у куклы — прорези вместо глаз и грунтовка; задник мастерской не спорит с
   геймплеем.
4. `python Tools\staging\act2\gen_act2.py --check` — повторная PIL-валидация
   staging-копии (независимо от Unity).

## 6. Риски

1. **Тинт.** `EnemyBalance.tint`/`BossBalance.tint` для этих персонажей — белый
   (или почти белый), иначе авторские цвета и фарфор станут грязными.
2. **Шарф Кукловода** создаётся только при `withScarf=true`; сортировка шарфа
   (`SortingBase+3`) перекрывает переднюю руку — для нитей это нормально.
3. **Задник 1024×512** — см. п.4, единственное место, где контракт акта I
   (1024×1024) отличается от ТЗ акта II.
4. **Новые id** (`boss.puppeteer`, `EnemyKind.Apprentice/Doll/Scissors`)
   потребуют данных/маппинга, но не правок скелета и анимаций.
5. **Стиль.** Головы/оружие нарисованы 2D-кистью в стиле отгруженных `heads/*` и
   `weapons/*`; части тела — перекрашенный базовый Blender-арт с оверлеями.
   При замене на 3D-арт сохранять холсты и пивоты из `manifest.json`.
6. **Регенерация** детерминирована; повторный прогон перезаписывает только
   `Tools/staging/act2/`.
