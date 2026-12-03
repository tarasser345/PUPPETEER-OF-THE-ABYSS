# Смоук-сценарий Акта III и финала (для `RuntimeSmokeTest.cs`, зона корневого агента)

Файл `Assets/Game/Editor/RuntimeSmokeTest.cs` этим агентом **не менялся** (по брифу — зона root).
Ниже — готовый фрагмент, который продолжает текущую раскадровку с фазы 19/20.

## Что обязательно поменять

Текущая фаза 20 (`RuntimeSmokeTest.Tick`) ждёт после победы над Кукловодом `tutorial`:
это старое поведение «сброс демо». Теперь корректный флоу — **загрузка `ice`** (Акт III).
Старая проверка упадёт с `Act II credits did not return to the demo loop: ice`.
Её нужно заменить на проверку `ice` и продолжить сценарий (фазы 20–25 ниже).

## Периоды (batch, ориентировочно)

| Фаза | Что ждём | Секунд |
|---|---|---|
| 20 | `ice` загружен, `BossPuppet.Active.BossId == "boss.black"` | после победы над Кукловодом ~10–12 с (карточка Акта II) |
| 21 | `BlackDefeated && RelicGlasses`, затем `GoToLevel("corridor")` | 7 |
| 22 | `corridor` загружен, затем `GoToLevel("cabinet")` | 5 |
| 23 | `cabinet` загружен, `boss.director` жив, убиваем | 5 |
| 24 | `DirectorDefeated` — идёт финальная сцена | 1.5 |
| 25 | финал отыгран: `tutorial`, `FinaleSeen`, `!PuppeteerDefeated` (забег сброшен) | 26–30 |

Общий таймаут в конце `Tick`: `if (phase >= 5 && elapsed > 170.0)` → поднять до `elapsed > 300.0`.

## Фрагмент для `RuntimeSmokeTest.Tick` (вставить после текущей фазы 19)

```csharp
if (phase == 20 && now - phaseStarted >= 20.0)
{
    GameContext ctx = Game.Ctx;
    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "ice")
    {
        Fail("Act III `ice` did not load: " +
             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
        return;
    }

    if (!GameSession.Act3Started)
    {
        Fail("Act3Started flag not set after the Act II card");
        return;
    }

    BossPuppet boss = BossPuppet.Active;
    if (boss == null || boss.BossId != "boss.black")
    {
        Fail("Mr. Black is not present on ice: " + (boss != null ? boss.BossId : "none"));
        return;
    }

    Debug.Log(Marker + " Act III ice loaded, killing Mr. Black");
    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
    phase = 21;
    phaseStarted = now;
    return;
}

if (phase == 21 && now - phaseStarted >= 7.0)
{
    if (!GameSession.BlackDefeated || !GameSession.RelicGlasses)
    {
        Fail("Mr. Black flags are not set (black=" + GameSession.BlackDefeated +
             " glasses=" + GameSession.RelicGlasses + ")");
        return;
    }

    Debug.Log(Marker + " Mr. Black defeated, glasses acquired; going to the corridor");
    GameBootstrap.GoToLevel("corridor");
    phase = 22;
    phaseStarted = now;
    return;
}

if (phase == 22 && now - phaseStarted >= 5.0)
{
    GameContext ctx = Game.Ctx;
    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "corridor")
    {
        Fail("Act III `corridor` did not load");
        return;
    }

    Debug.Log(Marker + " corridor loaded, going to the cabinet");
    GameBootstrap.GoToLevel("cabinet");
    phase = 23;
    phaseStarted = now;
    return;
}

if (phase == 23 && now - phaseStarted >= 5.0)
{
    GameContext ctx = Game.Ctx;
    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "cabinet")
    {
        Fail("Act III `cabinet` did not load");
        return;
    }

    BossPuppet boss = BossPuppet.Active;
    if (boss == null || boss.BossId != "boss.director")
    {
        Fail("The true-form Puppeteer is not present: " + (boss != null ? boss.BossId : "none"));
        return;
    }

    Debug.Log(Marker + " cabinet loaded, killing boss.director | " + GameSession.TrueEndingReport());
    boss.TryTakeHit(HitInfo.Make(9999, boss.Position, Vector2.right, 0f, HitKind.Light));
    phase = 24;
    phaseStarted = now;
    return;
}

if (phase == 24 && now - phaseStarted >= 1.5)
{
    if (!GameSession.DirectorDefeated)
    {
        Fail("DirectorDefeated flag was not set");
        return;
    }

    Debug.Log(Marker + " director defeated, waiting for the finale cards");
    phase = 25;
    phaseStarted = now;
    return;
}

if (phase == 25 && now - phaseStarted >= 28.0)
{
    GameContext ctx = Game.Ctx;
    if (ctx == null || ctx.Level == null || ctx.Level.Def.Id != "tutorial")
    {
        Fail("finale did not return to the demo loop: " +
             (ctx != null && ctx.Level != null ? ctx.Level.Def.Id : "no level"));
        return;
    }

    if (!GameSession.FinaleSeen)
    {
        Fail("FinaleSeen flag was not set after the credits");
        return;
    }

    if (GameSession.PuppeteerDefeated || GameSession.BlackDefeated)
    {
        Fail("run was not reset after the finale");
        return;
    }

    finished = true;
    Debug.Log(Marker + " PASS in " + (now - startedAt).ToString("0.0") + "s | " + tutorialReport +
              " | arena ok | " + foyerReport +
              " | boss intro cutscene ok | victory + hub + trader + shop ok | movement kit ok" +
              " | opera + Richter + relic ok | circus + Bonnie + ticket ok | trial room ok" +
              " | book + reveal scene ok | act2 workshop ok | act3 ice + black + glasses ok" +
              " | act3 corridor + cabinet + director ok | finale cards + demo reset ok" +
              " | trueEnding=" + GameSession.TrueEnding);
    Finish(0);
    return;
}
```

## Проверка истинной концовки в смоуке (опционально)

`GameSession.IsTrueEndingEligible()` в обычном прогоне почти наверняка `false` (в смоуке
не проходятся секреты/Тень/испытание в полном объёме). Для проверки ветки истинного эпилога
можно в фазе 24 выставить условия вручную **до** победы над `boss.director`:

```csharp
GameSession.BossDefeated = true;
GameSession.RichterDefeated = true;
GameSession.BonnieDefeated = true;
GameSession.PuppeteerDefeated = true;
GameSession.RelicMonocle = true;
GameSession.RelicTicket = true;
GameSession.TrialCleared = true;
GameSession.Box13Found = true;
GameSession.OperaSecretFound = true;
GameSession.CircusSecretFound = true;
GameSession.ShadowDefeated = true;
GameSession.PuppeteerRevealed = true;
GameSession.BookRead = true;
// ожидаем TrueEnding == true после финала, карточка — end3.true.*
```

(Проверка `TrueEndingReport()` полезна в логе: `bosses=1 trial=1 shadow=1 secrets=4/4 book=1 twist=1 eligible=1`.)

## Кадры для `ShotRunner` (зона root, предложение)

`24_ice` (вестибюль), `25_black` (босс Мистер Блэк), `26_corridor`, `27_cabinet`,
`28_director`, `29_finale` (карточка `end3.true.title` или титры). Задники/свет уже
настроены (`docs/23_ACT3_FINALE.md` §6); новых PNG для кадров не требуется.
