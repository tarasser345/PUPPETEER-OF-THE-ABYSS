# Интеграция оружия — что и куда подключить

Staging-прогон агента-оружейника. PNG лежат рядом с этим файлом; в `Assets/` **ничего не скопировано**.
Ниже — минимальный набор правок, чтобы оружие появилось в игре и «белые круги» у врагов/боссов исчезли.

> ## ⚠ СТАТУС НА 2026-12-03 (проверено по текущему HEAD)
>
> Коммит `a4c0242` уже включил в игру PNG (`Assets/Game/Resources/Art/weapons/`), новые значения
> `weaponSprite` в `GameBalance.EnsureDefaults`, `BossPuppet.BossWeaponSprite`, `EnemyBalance.shieldSprite`
> и отрисовку щита в `PuppetEnemy`. **Но остались два блокера:**
>
> 1. **`PuppetRig.ResolvePart` не исправлен** (`PuppetRig.cs:155-167`). Поэтому
>    `"weapons/usher_keycane"` превращается в `Art.Get("player/weapons/usher_keycane")` → `Art.Missing`
>    (белый кружок). Это видно на приложенных скриншотах `Presentation/shots/v0.16_heads_weapons_foyer.png`
>    и `..._opera.png`: у врагов/боссов белые круги вместо оружия. Тот же баг бьёт по новым головам
>    (`heads/...`), т.к. они идут через тот же `ResolvePart` → из голов тоже рендерится `Missing`.
>    **Нужен фикс §1 ниже — один метод, 5 строк.**
> 2. **Сохранённый `Assets/Game/Resources/Data/GameBalance.asset` не мигрирован**: у всех 13 врагов
>    в YAML стоит `weaponSprite: player/baton`. `EnsureDefaults` не перезаписывает непустые строки,
>    поэтому после фикса ResolvePart они получат старую дубинку, а не новое оружие. Нужна миграция
>    из §2 (или ручная правка YAML/инспектора).
>
> Ещё: копии PNG в `Assets/.../weapons/` — из более ранней итерации. Финал staging отличается у 7 файлов
> (`boss_bonnie_popper`, `boss_richter_baton`, `boss_usher_bell`, `clown_popper`, `judge_gavel`,
> `player_blade_v2`, `warden_mace` — подтянуты кромки/пропорции, убраны срезы по краю холста).
> Перед приёмкой скопировать **все 15** PNG из этой папки заново.
>
> Щит при этом уже работает без фикса ResolvePart: `PuppetEnemy` грузит `shieldSprite` через
> `Art.Get(ShieldSprite, P.Center)` напрямую — после перекопирования PNG его можно проверять.

## 0. Итоговая схема

```
Assets/Game/Resources/Art/weapons/<id>.png   ← скопировать PNG из этой папки (15 шт.)
weaponSprite = "weapons/<id>"                ← в EnemyBalance / BossBalance / GameBalance
```

- PPU = 256 (импортёр `Assets/Game/Editor/ArtImporter.cs` сам ставит Sprite, PPU 256, без сжатия/мипов —
  папка `Resources/Art/weapons/` подпадает под его правило `/Resources/Art/`).
- Пивот оружия — `P.Blade = (0.5, 0.0)`: низ PNG = кисть, рукоять внизу по центру.
  Пивот задаётся в рантайме (`Art.Get(path, pivot)`), в импортёре его выставлять не нужно.
- Щит `warden_towershield` — `P.Center = (0.5, 0.5)`, отдельный слот `shieldSprite`.
- Угол крепления в риге — 118° (`PuppetRig.cs:139-140`), менять не нужно.

## 1. Почему сейчас «белые круги» (корень бага)

`Assets/Game/Scripts/Player/PuppetRig.cs:155-167`:

```csharp
Sprite ResolvePart(string part, Vector2 pivot)
{
    if (PuppetCostume.Exists(CostumeId))
    {
        Sprite costume = Art.Get(PuppetCostume.PartPath(CostumeId, part), pivot);
        if (costume != Art.Missing) return costume;
    }
    return Art.Get("player/" + part, pivot);   // <— всегда добавляет префикс
}
```

Вызовы уже передают полный путь: `PuppetRig.Create(..., "player/blade")`, `EnemyBalance.weaponSprite = "player/baton"`.
В итоге получается `Art.Get("player/player/blade")` → `Resources.Load("Art/player/player/blade")` = null →
`Art.Missing` = белый кружок. Плюс `BossPuppet.cs:198` жёстко передаёт `"player/blade"`, поэтому у боссов
оружие тоже белое.

### Фикс (обязательный)

```csharp
// Assets/Game/Scripts/Player/PuppetRig.cs, ResolvePart
Sprite ResolvePart(string part, Vector2 pivot)
{
    bool explicitPath = part.IndexOf('/') >= 0;
    if (!explicitPath && PuppetCostume.Exists(CostumeId))
    {
        Sprite costume = Art.Get(PuppetCostume.PartPath(CostumeId, part), pivot);
        if (costume != Art.Missing)
        {
            return costume;
        }
    }

    return Art.Get(explicitPath ? part : "player/" + part, pivot);
}
```

После этого работают и старые пути (`player/blade`, `player/baton`), и новые (`weapons/<id>`).
Костюмный оверрайд для частей тела (`"torso"`, `"arm_upper"`…) остаётся как был — у них нет `/`.

## 2. EnemyBalance / GameBalance — оружие обычных врагов

`Assets/Game/Scripts/Data/EnemyBalance.cs` уже содержит `weaponSprite` — менять структуру не нужно.

В `GameBalance.EnsureDefaults()` проставить значения новым видам (`GameBalance.cs:127-224`):

| EnemyKind | weaponSprite | файл |
|---|---|---|
| `Usher` | `weapons/usher_keycane` | usher_keycane.png |
| `Porter` | `weapons/porter_suitcase` | porter_suitcase.png |
| `Conductor` | `weapons/conductor_baton` | conductor_baton.png |
| `Violinist` | `weapons/violinist_bow` | violinist_bow.png |
| `Juggler` | `weapons/juggler_pin` | juggler_pin.png |
| `Strongman` | `weapons/strongman_barbell` | strongman_barbell.png |
| `Clown` | `weapons/clown_popper` | clown_popper.png |
| `Warden` | `weapons/warden_mace` (+ щит) | warden_mace.png |
| `Judge` | `weapons/judge_gavel` | judge_gavel.png |

`Guard/Executioner/Grunt/Trainee` могут остаться с `player/baton` (после фикса из п.1 он резконтится и
дубинка появится) — либо дать им `weapons/usher_keycane` как альтернативу.

### Миграция уже сохранённого `GameBalance.asset`

В `Assets/Game/Resources/Data/GameBalance.asset` сейчас у всех врагов записано `weaponSprite: player/baton`.
`EnsureDefaults` не перезаписывает непустые поля, поэтому нужна явная миграция в конце `EnsureDefaults`
(или ручная правка строк в ассете). Пример:

```csharp
static string DefaultWeapon(EnemyKind kind)
{
    switch (kind)
    {
        case EnemyKind.Usher:     return "weapons/usher_keycane";
        case EnemyKind.Porter:    return "weapons/porter_suitcase";
        case EnemyKind.Conductor: return "weapons/conductor_baton";
        case EnemyKind.Violinist: return "weapons/violinist_bow";
        case EnemyKind.Juggler:   return "weapons/juggler_pin";
        case EnemyKind.Strongman: return "weapons/strongman_barbell";
        case EnemyKind.Clown:     return "weapons/clown_popper";
        case EnemyKind.Warden:    return "weapons/warden_mace";
        case EnemyKind.Judge:     return "weapons/judge_gavel";
        default:                  return "player/baton";
    }
}

// в EnsureDefaults(), после блока добавления врагов:
for (int i = 0; i < enemies.Count; i++)
{
    EnemyBalance e = enemies[i];
    if (e != null && (string.IsNullOrEmpty(e.weaponSprite) || e.weaponSprite == "player/baton"))
    {
        e.weaponSprite = DefaultWeapon(e.kind);
    }
}
```

Осторожно: если у Grunt/Executioner/Trainee намеренно осталась дубинка — `DefaultWeapon` для них
вернёт `player/baton`, поведение не изменится.

## 3. BossBalance / BossPuppet — оружие боссов

Сейчас `BossBalance` не имеет поля оружия, а `BossPuppet.BuildVisuals()` (строка ~197) жёстко передаёт
`"player/blade"`. Добавить:

```csharp
// Assets/Game/Scripts/Data/BossBalance.cs, секция [Header("Вид")]
public string weaponSprite = "";
```

```csharp
// Assets/Game/Scripts/Enemies/PuppetPuppet.cs — поле и инициализация
string weaponSprite = "player/blade";
// в Init(data): weaponSprite = string.IsNullOrEmpty(data.weaponSprite)
//     ? "player/blade" : data.weaponSprite;
// в BuildVisuals():
rig = PuppetRig.Create(transform, Vector3.zero, tint, scale, true, Sorting.Enemy,
    headSprite, 1.15f, withScarf, weaponSprite, costumeId);   // вместо "player/blade"
```

Значения по умолчанию в `GameBalance.EnsureDefaults()` (или в самом ассете):

| BossBalance.id | weaponSprite |
|---|---|
| `boss.usher` | `weapons/boss_usher_bell` |
| `boss.richter` | `weapons/boss_richter_baton` |
| `boss.bonnie` | `weapons/boss_bonnie_popper` |
| `boss.shadow` | `player/blade` |

## 4. Щит смотрителя — отдельный слот `shieldSprite`

Сейчас щит — белая полоса `Art.Solid` с цветом (`PuppetEnemy.cs:216-222`). Добавить в `EnemyBalance`:

```csharp
[Header("Бутафор-щитоносец")]
public bool shield;
public string shieldSprite = "";
```

В `PuppetEnemy.cs` (объявление поля, Init и BuildVisuals):

```csharp
public string ShieldSprite = "";
// Init: ShieldSprite = data.shieldSprite;
// BuildVisuals:
if (Shield)
{
    shieldRenderer = Util.NewRenderer("Shield", transform, Sorting.Enemy + 2);
    bool hasArt = !string.IsNullOrEmpty(ShieldSprite);
    shieldRenderer.sprite = hasArt ? Art.Get(ShieldSprite, P.Center) : Art.Solid;
    shieldRenderer.transform.localScale = hasArt
        ? new Vector3(0.92f, 0.92f, 1f)          // подбирается на глаз: 0.75×1.0 юнита при scale=1
        : new Vector3(0.16f, 0.62f, 1f);
    shieldRenderer.color = hasArt ? Color.white : new Color(0.42f, 0.46f, 0.52f);
}
```

Поставить `shieldSprite = "weapons/warden_towershield"` для `Warden` (и при желании для `Guard`).
Позиция щита (`PuppetEnemy.cs:453-457`, `facing*0.42f, 0.92f`) остаётся — при необходимости подвинуть
(x ~0.46, y ~1.0) уже по скриншотам.

## 5. Клинок игрока v2 (опционально)

`player_blade_v2.png` — 64×256, `P.Blade`, тот же контракт, что `player/blade.png`.
Два варианта:
1. оставить как `weapons/player_blade_v2` и передать игроку `weaponSprite = "weapons/player_blade_v2"`;
2. заменить сам `Resources/Art/player/blade.png` (путь в коде не меняется).

⚠ `Tools/gen_art_characters.py` перезаписывает `player/blade.png`, если его запустить.
После ручной замены старый генератор не запускать (см. `docs/09_ART_BLENDER.md`).

## 6. Остальное

- `chandelier_chain` — для будущего `EnemyKind.Chandelier` (сейчас такого вида нет, P1-бестиарий);
  также годится как крюк-ловушка/декор сцены.
- Снаряды (`EnemyProjectile`) можно переиспользовать те же PNG: ключи → `usher_keycane`,
  багаж → `porter_suitcase`, кегли → `juggler_pin`.
- Порядок проверки: `verify_unity` (0 ошибок) → `verify_play` → `verify_shots`, затем визуально
  оценить масштаб и поворот (118°) на скриншотах.

## 7. Риски

1. **Миграция ассета**: без явной миграции сохранённый `GameBalance.asset` останется с `player/baton`
   (после фикса ResolvePart там будет дубинка — не белый круг, но и не новое оружие).
2. **Fix ResolvePart** затрагивает общий путь резолва частей — прогнать смоук/скриншоты для всех
   персонажей (герой, боссы, костюмы), проверить, что костюмы по-прежнему подставляются.
3. **Щит**: без поля `shieldSprite` останется белая полоса; при подключении подобрать масштаб/позицию.
4. **Масштаб спрайтов**: оружие рисуется 1:1 к PPU 256; у крупных предметов (штанга 128×256,
   щит 192×256) силуэт может заходить на тело — это визуальный, не боевой контакт (хитбоксы в данных).
5. **Асимметрия**: все предметы спроектированы «рабочей частью вверх» под поворот 118°; если на
   скриншотах деталь смотрит не туда — крутить только `weapon.localRotation`, не спрайт.
6. **Непрозрачная доля** у чемодана 69% (лимит 70%) — если кто-то будет ретушировать вручную,
   следить за лимитом 5–70% (проверка в `verify_weapons.py`).
7. **Импорт Unity**: папка `Resources/Art/weapons/` подхватится `ArtImporter` автоматически;
   .meta сгенерирует Unity (в staging их нет — это нормально).
