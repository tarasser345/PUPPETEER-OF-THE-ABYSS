# Архитектура

Проект намеренно устроен так, чтобы **не зависеть от префабов, сцен и импортированных ассетов**:
мир собирается кодом, данные лежат в текстовых файлах, графика грузится из `Resources`.
Это позволяет вести проект в git без бинарных конфликтов и генерировать контент скриптами.

## Поток запуска

```
Scene (пустая) 
  └─ GameBootstrap   [DefaultExecutionOrder(-100)]
       Awake
        ├─ инженерные настройки: layers, Physics2D, fixedDeltaTime, Random seed
        ├─ L.Init()                 — язык (PlayerPrefs или системный)
        ├─ BuildServices()          — TimeFx, ScreenFade, GameAudio, CameraRig, Hud, PauseMenu, World
        ├─ GameSession.ResetRun()   — сердца, чекпоинт, смерти
        └─ LoadLevelInternal(id)
             ├─ LevelCatalog.Get(id)      — парсинг ASCII из Resources/Levels
             ├─ LevelBuilder.Build()      — коллайдеры, тайлы, декор, враги, двери, зоны
             ├─ PlayerController.Spawn()  — игрок + PuppetRig
             └─ CameraRig.SnapToTarget()  — привязка и границы
```

Если сцена вообще пустая (например, стандартная Untitled), `[RuntimeInitializeOnLoadMethod(AfterSceneLoad)]`
создаёт `GameBootstrap` автоматически — это аварийный путь запуска.

## Ключевые объекты

| Класс | Ответственность |
|---|---|
| `GameBootstrap` | жизненный цикл: сервисы, загрузка уровня, переходы, смерть, рестарт |
| `GameContext` / `Game` | контейнер ссылок на подсистемы (упрощённый service locator) |
| `GameSession` | статическое состояние забега: сердца, чекпоинт, смерти, текущий уровень |
| `PlayerController` | конечный автомат: Free / Dodge / Attack / Parry / Hurt / Dead + физика |
| `PuppetRig` | сборка куклы из спрайтов и процедурная анимация |
| `LevelBuilder` | ASCII → геометрия, коллайдеры, декор, спавны |
| `LevelCatalog` | чтение и парсинг `Resources/Levels/*.txt` |
| `PuppetEnemy` | ИИ: Idle → Chase → Windup → Strike → Recover, плюс Stagger/Dead |
| `Hud` | сердца-спрайты + IMGUI-текст (подсказки, попапы, смерть, debug) |
| `CameraRig` | следование, границы, тряска, виньетка |
| `Vfx` / `VfxRunner` | пул спрайтовых эффектов |
| `GameAudio` | синтез всех звуков в рантайме через `AudioClip.Create` |
| `Art` | загрузка текстур из Resources, создание спрайтов, аддитивный материал, заглушки |

## Боевая модель

```
PlayerController.DoHitQuery()
   └─ Physics2D.OverlapBoxAll(EnemyMask) → IEnemy.TryTakeHit(HitInfo)
                                                └─ Pips -= Damage, вспышка, отскок, смерть

PuppetEnemy.DoStrike()
   └─ Physics2D.OverlapBox(PlayerMask) → PlayerController.ReceiveAttack(HitInfo, IEnemy)
                                             ├─ Dodge i-frames → промах
                                             ├─ окно парирования → ParrySuccess → OnParried
                                             └─ иначе TakeDamage → GameSession.Damage → смерть
```

`HitInfo` — единственный «контракт урона»: количество стежков, точка, направление, отбрасывание,
тип (Light/Heavy/Ranged/Riposte/Enemy/Hazard) и флаг парируемости.

## Здоровье

`GameSession.Pips` — единая шкала (5 сердец × 4 = 20). HUD читает её каждый кадр и выбирает
спрайт `ui/heart_{0..4}` для каждого сердца. Никакой отдельной модели здоровья у игрока нет —
это упрощает респавн и будущие сохранения.

## Слои и физика

| Слой | Индекс | Назначение |
|---|---|---|
| Player | 8 | игрок (dynamic RB, gravityScale 0 — гравитация своя) |
| Enemy | 9 | враги (dynamic RB, обычная гравитация) |
| Ground | 10 | статичная геометрия |
| OneWay | 11 | платформы с `PlatformEffector2D` |
| Hazard | 12 | шипы (коллизии отключены, урон через overlap-запрос) |
| Interact | 13 | двери, софиты (коллизии отключены, поиск через `OverlapCircle`) |
| Fx | 14 | эффекты, ни с чем не сталкиваются |

Матрица столкновений настраивается в рантайме (`Layers.ConfigureCollisionMatrix`), поэтому
проект работает даже если слои ещё не переименованы в редакторе.

## Данные уровня

`Assets/Game/Resources/Levels/*.txt`:

```
id: tutorial
name: level.tutorial
next: arena
background: backstage
camera: 6.8
---
<ASCII-карта>
```

Заголовок — `ключ: значение`, разделитель `---`, дальше карта. Строки добиваются до одинаковой
длины, координаты клетки: `x = col + 0.5`, `y = Height - 1 - row`.

Генератор `Tools/gen_levels.py` собирает карту из примитивов (`rect`, `floor`, `put`) — так проще
держать геометрию в голове и получать превью `Tools/level_*.png`.

## Графика

`Resources/Art/<категория>/<имя>.png` → `Resources.Load<Texture2D>` → `Sprite.Create` с нужным
pivot и PPU 256. Спрайты кэшируются по ключу `path|pivot|ppu`.

- Если файла нет — возвращается белая скруглённая заглушка (игра не падает).
- Тайловые слои (пол, стены, портьеры) рисуются через `SpriteRenderer.drawMode = Tiled` + `Repeat`.
- Аддитивные эффекты — один общий материал `Sprites/Default` с `Blend One One` (не зависит от URP/Built-in).

## Расширение

| Задача | Куда смотреть |
|---|---|
| Новый враг | `EnemyKind` + `PuppetEnemy.Setup()` + буква в ASCII + `LevelBuilder.BuildEntities` |
| Новый тип атаки | массив `LightCombo` / `StartRanged` + `Projectile` в `PlayerController` |
| Новая механика | новый `ActionState` + ветка в `FixedUpdate` и `FeedRig` |
| Новый декор | `LevelBuilder.BuildDecor` + буква в карте |
| Новый звук | `Sfx` + функция-синтезатор в `GameAudio` |
| Новый текст | `LocalizationTable` (RU + EN) |
| Новая сцена | `LevelCatalog` подхватит любой `.txt` из `Resources/Levels` |

## Осознанные упрощения

1. **Одна сцена на уровень**, переход — пересборка мира в той же сцене. Позже: additive-загрузка.
2. **Нет Animator** — процедурная анимация; замена на кадры не потребует менять геймплей.
3. **IMGUI вместо uGUI** — минус пакеты, плюс скорость итераций; для релиза заменить.
4. **Глобальный хитстоп** через `Time.timeScale` — в кооперативе не сработает, здесь достаточно.
5. **Враги не прыгают** — карта проектируется так, чтобы они стояли на полу.
