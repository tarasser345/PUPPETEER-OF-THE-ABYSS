# Тексты Акта II — «Кукольная мастерская» (RU / EN)

Пасс сценариста-локализатора: 28 запрошенных ключей + 4 ключа для паритета с существующим
кодом (помечены `*`). Тон сверен с `docs/12_STORY.md` (`docs/16_DIALOGUES.md` — регистр и правила),
формат ключей — с `Assets/Game/Scripts/Core/LocalizationTable.cs`.

Все ключи **новые**: существующие `poster.workshop.*`, `outro.act2.*`, `end.*`, `cutscene.usher.*`
и т.д. не переименовываются и не перезаписываются.

---

## 0. Канон и тон (кратко)

- **Кукловод — заказчик.** Он заказал театр/кукол/роли и всё ещё ждёт сдачи; **Кристиан — первая
  кукла**, герой — **последняя работа** без имени и номера (`docs/12`, афиша «Заказчик не указан.
  Он всё ещё ждёт.», записка `poster.workshop.lore`).
- Кукловод говорит как **усталый режиссёр**: вежливое «вы», короткие фразы, счёт и сроки вместо
  угроз, **без пафоса**. Он не кричит и не злодействует — он принимает работу.
- Сквозные образы Акта II: **заказ, примерка, нить, сдача, сезон, второй звонок, занавес**.
- Никакой графической жестокости: ужас — бумага, свет, пустота, нити (правила `docs/16`).
- «Детям и куклам вход воспрещён…» — канонная формула афиш; в мастерской она про **примерку**.
- Чекпоинт в текстах — **софит**, не «костёр».

---

## 1. Сводная таблица ключей

> В таблице переносы строк показаны как `\n` (два символа); в C#-блоках ниже — настоящее
> экранирование `\n` и `\"`. Ключи с `*` добавлены для паритета с кодом, их можно не локализовать
> отдельно, но без них `CutsceneDirector`/`HallVoice` подставят реплики Администратора.

| # | ключ | RU | EN |
|---|---|---|---|
| 1 | `intro.workshop.card` | КУКОЛЬНАЯ МАСТЕРСКАЯ · АКТ II | THE PUPPET WORKSHOP · ACT II |
| 2 | `intro.workshop.line` | КУКЛОВОД: «Дверь открыта. Не трогайте незаконченное — оно ещё не решило, чьё. И не заставляйте ждать: я жду с прошлого сезона.» | THE PUPPETEER: "The door is open. Do not touch the unfinished — it has not yet decided whose it is. And do not keep me waiting: I have been waiting since last season." |
| 3 | `level.workshop` | КУКОЛЬНАЯ МАСТЕРСКАЯ | THE PUPPET WORKSHOP |
| 4 | `workshop.note1` | ЗАКАЗ № 1 · Кукла-администратор. Мужской костюм, стеклянные глаза, голос не требуется: он должен считать, а не говорить. Заказчик не назвался. Оплата вперёд, душами. Сезон 1893/94.\n\nВнизу, рукой мастера: «Первую куклу не подписывать. Пусть думает, что она просто работает.» | ORDER No. 1 · An administrative puppet. Men's suit, glass eyes, no voice required: it must count, not speak. The client gave no name. Paid in advance, in souls. Season 1893/94.\n\nAt the bottom, in the master's hand: "Do not sign the first puppet. Let it think it simply works." |
| 5 | `workshop.note2` | Подмастерью. Ты трижды перепутал лица — оставь как есть: заказчик сказал, лицо не главное, главное — чтобы двигалось. Незаконченных не трогай: они ещё не решили, чьи они. И если кукла движется без нити — не радуйся. Приходи и говори мне. | To the apprentice. You have mixed up the faces three times — leave them as they are: the client said the face is not the point, the point is that it moves. Do not touch the unfinished: they have not yet decided whose they are. And if a puppet moves without a string — do not rejoice. Come and tell me. |
| 6 | `workshop.note3` | ПОСЛЕДНЯЯ РАБОТА · без имени, без номера. Маска фарфоровая, трещину не шпаклевать — так задумано. Нить оставить свободной с обеих сторон: он сам найдёт, за что взяться. Заказчик велел не спешить. Сезон не объявлен. | THE LAST WORK · no name, no number. A porcelain mask; do not fill the crack — that is intended. Leave the string loose at both ends: he will find something to hold on to himself. The client told us not to hurry. Season not announced. |
| 7 | `workshop.poster.title` `*` | МАСТЕРСКАЯ · ПРИЁМ ЗАКАЗОВ | THE WORKSHOP · ORDERS TAKEN |
| 8 | `workshop.poster.lore` | КУКОЛЬНЫЙ ТЕАТРЪ · МАСТЕРСКАЯ, ПРИЁМНЫЙ ЧАС\nКукла простая — 3 души. Кукла с ролью — 7. Кукла с именем — по договору; имя не возвращается.\nНезаконченное не продаётся. Незаконченное не выбирает.\nЗаказчик, не назвавший имени, обслуживается первым.\nДетям и куклам вход воспрещён: они не переживут примерки.\n\nИз-под оторванного края:\n…ОЧЕРЕДЬ НЕ ПОДВИНЕТСЯ, ПОКА НЕ ПРИДЁТ ЗАКАЗЧИК. | THE PUPPET THEATRE · THE WORKSHOP, RECEIVING HOURS\nA simple puppet — 3 souls. A puppet with a role — 7. A puppet with a name — by special arrangement; the name is not returned.\nThe unfinished is not for sale. The unfinished does not choose.\nA client who gives no name is served first.\nChildren and puppets are not admitted: they will not survive the fitting.\n\nFrom under the torn edge:\n…THE QUEUE WILL NOT MOVE UNTIL THE CLIENT COMES. |
| 9 | `workshop.playbill.title` `*` | ПРОГРАММКА · МАСТЕРСКАЯ | PLAYBILL · THE WORKSHOP |
| 10 | `workshop.playbill.body` | «Сегодня в Мастерской: примерка ролей для тех, кого ещё не нарисовали. В программе — верстак, незаконченные куклы и заказчик, который не назвался. Один заказ в работе; остальные ждут своей очереди и своей нити.\nНе трогать незаконченное. Оно ещё не решило, чьё.\nДетям и куклам вход воспрещён: примерка может затянуться.\n\nВнизу рукой мастера: «Если заказчик не пришёл — работайте дальше. Театр не ждёт тех, кто ждёт.» | "Tonight in the Workshop: a fitting of roles for those not yet drawn. On the programme — the bench, the unfinished puppets and the client who gave no name. One order in progress; the rest wait their turn and their string.\nDo not touch the unfinished. It has not decided whose it is.\nChildren and puppets are not admitted: the fitting may run long.\n\nAt the bottom, in the master's hand: 'If the client has not come — keep working. The theatre does not wait for those who wait.'" |
| 11 | `boss.puppeteer` | КУКЛОВОД | THE PUPPETEER |
| 12 | `boss.puppeteer.title` | РЕЖИССЁР · ЗАКАЗЧИК | THE DIRECTOR · THE CLIENT |
| 13 | `cutscene.puppeteer.stage` | «Продолжайте. Свет я оставил вам. Репетиция была долгой — не портите финал.» | "Go on. I left the light on for you. The rehearsal was long — do not spoil the finale." |
| 14 | `cutscene.puppeteer.player` `*` | «Вы пришли раньше срока. Впрочем, все мои куклы приходят раньше срока.» | "You came earlier than scheduled. Then again, all my puppets come earlier than scheduled." |
| 15 | `cutscene.puppeteer.line1` | «Я не требую поклона. Я требую доиграть до конца: за эту роль заплачено вперёд.» | "I do not ask for a bow. I ask you to play it to the end: this role was paid for in advance." |
| 16 | `cutscene.puppeteer.line2` | «Кристиан был первой куклой. Вы — последней работой. Разница лишь в том, что вы уже знаете, кто держит нити.» | "Christian was the first puppet. You are the last work. The only difference is that you already know who holds the strings." |
| 17 | `cutscene.puppeteer.victory1` | «…Довольно. Уберите свет. Я не люблю, когда сцена пустует.» | "...Enough. Take the light away. I dislike an empty stage." |
| 18 | `cutscene.puppeteer.victory2` | «Мастерская ваша. Куклы доиграют без режиссёра — они всегда умели лучше меня. Кристиану не говорите, что я это сказал.» | "The workshop is yours. The puppets will finish the play without a director — they were always better at it than I was. Do not tell Christian I said that." |
| 19 | `cutscene.puppeteer.intermission` | «Антракт. У кукол его нет — у меня есть.» | "An intermission. Puppets do not get one — I do." |
| 20 | `cutscene.puppeteer.parry1` | «Нить нужно резать, а не тянуть. Наконец-то кто-то прочитал инструкцию.» | "A string must be cut, not pulled. Finally someone has read the instructions." |
| 21 | `cutscene.puppeteer.lowhp` | «Последняя связка. Доиграйте — я досмотрю.» | "The last string. Play it out — I will watch." |
| 22 | `cutscene.puppeteer.player_death` | «Занавес. Куклу соберут заново; заказ оплачен вперёд.» | "Curtain. The puppet will be reassembled; the order is paid in advance." |
| 23 | `end2.title` | АКТ II · ЗАНАВЕС | ACT II · THE CURTAIN |
| 24 | `end2.body` | Мастерская остановлена. Свет остался один — тот, что вы не погасили.\nНити свободны, куклы собраны заново. Заказчик ушёл, не дождавшись сдачи.\n\nДемо-фрагмент: Акт II завершён. Акт III — в разработке. | The workshop has stopped. One light remains — the one you did not put out.\nThe strings are loose, the puppets reassembled. The client left before the handover.\n\nDemo fragment: Act II is complete. Act III is in development. |
| 25 | `credits.title` | КУКЛОВОДЫ БЕЗДНЫ | PUPPETEERS OF THE ABYSS |
| 26 | `credits.line1` | АКТ I · ПЫЛЬ И НИТИ | ACT I · DUST AND STRINGS |
| 27 | `credits.line2` | АКТ II · КУКОЛЬНАЯ МАСТЕРСКАЯ | ACT II · THE PUPPET WORKSHOP |
| 28 | `credits.line3` | Режиссёр — Кукловод. Куклы — вы. Зал — пуст. | Directed by the Puppeteer. Puppets: you. The hall: empty. |
| 29 | `credits.line4` | Спасибо, что дошли до занавеса. | Thank you for staying until the curtain. |
| 30 | `credits.line5` | Демо-фрагмент · продолжение следует. | Demo fragment · to be continued. |
| 31 | `outro.act3.teaser` | АКТ III · ЛЕДОВЫЙ ДВОРЕЦ\nСезон наконец объявлен. Там заказывают не кукол — роли.\nНе опаздывайте: второй звонок уже прозвенел. | ACT III · THE ICE PALACE\nThe season has finally been announced. There they commission roles, not puppets.\nDo not be late: the second bell has already rung. |
| 32 | `voice.enter_workshop` `*` | ГОЛОС ИЗ ЗАЛА: «Мастерская. Не стойте под нитями: они не различают живых и готовых.» | VOICE FROM THE HALL: "The workshop. Do not stand under the strings: they do not distinguish the living from the finished." |

Итого: **28 запрошенных + 4 служебных (`*`) = 32 ключа**.

---

## 2. C# — готовые строки для `LocalizationTable.Ru`

Вставить в словарь `Ru` (рядом с блоком `// --- Диалоги: боссы ---`), синтаксис и стиль — как в
существующем файле. Переносы — `\n`, кавычки RU — «ёлочки», экранирование не требуется.

```csharp
            // === АКТ II · КУКОЛЬНАЯ МАСТЕРСКАЯ (RU) ===
            { "intro.workshop.card", "КУКОЛЬНАЯ МАСТЕРСКАЯ · АКТ II" },
            { "intro.workshop.line", "КУКЛОВОД: «Дверь открыта. Не трогайте незаконченное — оно ещё не решило, чьё. И не заставляйте ждать: я жду с прошлого сезона.»" },
            { "level.workshop", "КУКОЛЬНАЯ МАСТЕРСКАЯ" },
            { "workshop.note1", "ЗАКАЗ № 1 · Кукла-администратор. Мужской костюм, стеклянные глаза, голос не требуется: он должен считать, а не говорить. Заказчик не назвался. Оплата вперёд, душами. Сезон 1893/94.\n\nВнизу, рукой мастера: «Первую куклу не подписывать. Пусть думает, что она просто работает.»" },
            { "workshop.note2", "Подмастерью. Ты трижды перепутал лица — оставь как есть: заказчик сказал, лицо не главное, главное — чтобы двигалось. Незаконченных не трогай: они ещё не решили, чьи они. И если кукла движется без нити — не радуйся. Приходи и говори мне." },
            { "workshop.note3", "ПОСЛЕДНЯЯ РАБОТА · без имени, без номера. Маска фарфоровая, трещину не шпаклевать — так задумано. Нить оставить свободной с обеих сторон: он сам найдёт, за что взяться. Заказчик велел не спешить. Сезон не объявлен." },
            { "workshop.poster.title", "МАСТЕРСКАЯ · ПРИЁМ ЗАКАЗОВ" },
            { "workshop.poster.lore", "КУКОЛЬНЫЙ ТЕАТРЪ · МАСТЕРСКАЯ, ПРИЁМНЫЙ ЧАС\nКукла простая — 3 души. Кукла с ролью — 7. Кукла с именем — по договору; имя не возвращается.\nНезаконченное не продаётся. Незаконченное не выбирает.\nЗаказчик, не назвавший имени, обслуживается первым.\nДетям и куклам вход воспрещён: они не переживут примерки.\n\nИз-под оторванного края:\n…ОЧЕРЕДЬ НЕ ПОДВИНЕТСЯ, ПОКА НЕ ПРИДЁТ ЗАКАЗЧИК." },
            { "workshop.playbill.title", "ПРОГРАММКА · МАСТЕРСКАЯ" },
            { "workshop.playbill.body", "«Сегодня в Мастерской: примерка ролей для тех, кого ещё не нарисовали. В программе — верстак, незаконченные куклы и заказчик, который не назвался. Один заказ в работе; остальные ждут своей очереди и своей нити.\nНе трогать незаконченное. Оно ещё не решило, чьё.\nДетям и куклам вход воспрещён: примерка может затянуться.\n\nВнизу рукой мастера: «Если заказчик не пришёл — работайте дальше. Театр не ждёт тех, кто ждёт.»" },
            { "boss.puppeteer", "КУКЛОВОД" },
            { "boss.puppeteer.title", "РЕЖИССЁР · ЗАКАЗЧИК" },
            { "cutscene.puppeteer.stage", "«Продолжайте. Свет я оставил вам. Репетиция была долгой — не портите финал.»" },
            { "cutscene.puppeteer.player", "«Вы пришли раньше срока. Впрочем, все мои куклы приходят раньше срока.»" },
            { "cutscene.puppeteer.line1", "«Я не требую поклона. Я требую доиграть до конца: за эту роль заплачено вперёд.»" },
            { "cutscene.puppeteer.line2", "«Кристиан был первой куклой. Вы — последней работой. Разница лишь в том, что вы уже знаете, кто держит нити.»" },
            { "cutscene.puppeteer.victory1", "«…Довольно. Уберите свет. Я не люблю, когда сцена пустует.»" },
            { "cutscene.puppeteer.victory2", "«Мастерская ваша. Куклы доиграют без режиссёра — они всегда умели лучше меня. Кристиану не говорите, что я это сказал.»" },
            { "cutscene.puppeteer.intermission", "«Антракт. У кукол его нет — у меня есть.»" },
            { "cutscene.puppeteer.parry1", "«Нить нужно резать, а не тянуть. Наконец-то кто-то прочитал инструкцию.»" },
            { "cutscene.puppeteer.lowhp", "«Последняя связка. Доиграйте — я досмотрю.»" },
            { "cutscene.puppeteer.player_death", "«Занавес. Куклу соберут заново; заказ оплачен вперёд.»" },
            { "end2.title", "АКТ II · ЗАНАВЕС" },
            { "end2.body", "Мастерская остановлена. Свет остался один — тот, что вы не погасили.\nНити свободны, куклы собраны заново. Заказчик ушёл, не дождавшись сдачи.\n\nДемо-фрагмент: Акт II завершён. Акт III — в разработке." },
            { "credits.title", "КУКЛОВОДЫ БЕЗДНЫ" },
            { "credits.line1", "АКТ I · ПЫЛЬ И НИТИ" },
            { "credits.line2", "АКТ II · КУКОЛЬНАЯ МАСТЕРСКАЯ" },
            { "credits.line3", "Режиссёр — Кукловод. Куклы — вы. Зал — пуст." },
            { "credits.line4", "Спасибо, что дошли до занавеса." },
            { "credits.line5", "Демо-фрагмент · продолжение следует." },
            { "outro.act3.teaser", "АКТ III · ЛЕДОВЫЙ ДВОРЕЦ\nСезон наконец объявлен. Там заказывают не кукол — роли.\nНе опаздывайте: второй звонок уже прозвенел." },
            { "voice.enter_workshop", "ГОЛОС ИЗ ЗАЛА: «Мастерская. Не стойте под нитями: они не различают живых и готовых.»" },
```

---

## 3. C# — готовые строки для `LocalizationTable.En`

Тот же порядок; двойные кавычки внутри текста экранированы `\"`, переносы — `\n`.

```csharp
            // === ACT II · THE PUPPET WORKSHOP (EN) ===
            { "intro.workshop.card", "THE PUPPET WORKSHOP · ACT II" },
            { "intro.workshop.line", "THE PUPPETEER: \"The door is open. Do not touch the unfinished — it has not yet decided whose it is. And do not keep me waiting: I have been waiting since last season.\"" },
            { "level.workshop", "THE PUPPET WORKSHOP" },
            { "workshop.note1", "ORDER No. 1 · An administrative puppet. Men's suit, glass eyes, no voice required: it must count, not speak. The client gave no name. Paid in advance, in souls. Season 1893/94.\n\nAt the bottom, in the master's hand: \"Do not sign the first puppet. Let it think it simply works.\"" },
            { "workshop.note2", "To the apprentice. You have mixed up the faces three times — leave them as they are: the client said the face is not the point, the point is that it moves. Do not touch the unfinished: they have not yet decided whose they are. And if a puppet moves without a string — do not rejoice. Come and tell me." },
            { "workshop.note3", "THE LAST WORK · no name, no number. A porcelain mask; do not fill the crack — that is intended. Leave the string loose at both ends: he will find something to hold on to himself. The client told us not to hurry. Season not announced." },
            { "workshop.poster.title", "THE WORKSHOP · ORDERS TAKEN" },
            { "workshop.poster.lore", "THE PUPPET THEATRE · THE WORKSHOP, RECEIVING HOURS\nA simple puppet — 3 souls. A puppet with a role — 7. A puppet with a name — by special arrangement; the name is not returned.\nThe unfinished is not for sale. The unfinished does not choose.\nA client who gives no name is served first.\nChildren and puppets are not admitted: they will not survive the fitting.\n\nFrom under the torn edge:\n…THE QUEUE WILL NOT MOVE UNTIL THE CLIENT COMES." },
            { "workshop.playbill.title", "PLAYBILL · THE WORKSHOP" },
            { "workshop.playbill.body", "\"Tonight in the Workshop: a fitting of roles for those not yet drawn. On the programme — the bench, the unfinished puppets and the client who gave no name. One order in progress; the rest wait their turn and their string.\nDo not touch the unfinished. It has not decided whose it is.\nChildren and puppets are not admitted: the fitting may run long.\n\nAt the bottom, in the master's hand: 'If the client has not come — keep working. The theatre does not wait for those who wait.'\"" },
            { "boss.puppeteer", "THE PUPPETEER" },
            { "boss.puppeteer.title", "THE DIRECTOR · THE CLIENT" },
            { "cutscene.puppeteer.stage", "\"Go on. I left the light on for you. The rehearsal was long — do not spoil the finale.\"" },
            { "cutscene.puppeteer.player", "\"You came earlier than scheduled. Then again, all my puppets come earlier than scheduled.\"" },
            { "cutscene.puppeteer.line1", "\"I do not ask for a bow. I ask you to play it to the end: this role was paid for in advance.\"" },
            { "cutscene.puppeteer.line2", "\"Christian was the first puppet. You are the last work. The only difference is that you already know who holds the strings.\"" },
            { "cutscene.puppeteer.victory1", "\"...Enough. Take the light away. I dislike an empty stage.\"" },
            { "cutscene.puppeteer.victory2", "\"The workshop is yours. The puppets will finish the play without a director — they were always better at it than I was. Do not tell Christian I said that.\"" },
            { "cutscene.puppeteer.intermission", "\"An intermission. Puppets do not get one — I do.\"" },
            { "cutscene.puppeteer.parry1", "\"A string must be cut, not pulled. Finally someone has read the instructions.\"" },
            { "cutscene.puppeteer.lowhp", "\"The last string. Play it out — I will watch.\"" },
            { "cutscene.puppeteer.player_death", "\"Curtain. The puppet will be reassembled; the order is paid in advance.\"" },
            { "end2.title", "ACT II · THE CURTAIN" },
            { "end2.body", "The workshop has stopped. One light remains — the one you did not put out.\nThe strings are loose, the puppets reassembled. The client left before the handover.\n\nDemo fragment: Act II is complete. Act III is in development." },
            { "credits.title", "PUPPETEERS OF THE ABYSS" },
            { "credits.line1", "ACT I · DUST AND STRINGS" },
            { "credits.line2", "ACT II · THE PUPPET WORKSHOP" },
            { "credits.line3", "Directed by the Puppeteer. Puppets: you. The hall: empty." },
            { "credits.line4", "Thank you for staying until the curtain." },
            { "credits.line5", "Demo fragment · to be continued." },
            { "outro.act3.teaser", "ACT III · THE ICE PALACE\nThe season has finally been announced. There they commission roles, not puppets.\nDo not be late: the second bell has already rung." },
            { "voice.enter_workshop", "VOICE FROM THE HALL: \"The workshop. Do not stand under the strings: they do not distinguish the living from the finished.\"" },
```

---

## 4. Как интегрировать (LocalizationTable / GameAudio / сценарий)

### 4.1. `LocalizationTable`
- Вставить блок RU в `LocalizationTable.Ru`, блок EN — в `LocalizationTable.En` (порядок внутри
  словаря не важен; дубликатов с существующими ключами нет — проверено).
- Ничего не удалять: `poster.workshop.title/lore`, `outro.act2.title/body`, `end.*` остаются
  ключами Акта I (финальная карточка первого акта).
- `boss.puppeteer.title` — отдельная строка титула; текущий `Hud.ShowTitle` умеет только один ключ,
  поэтому либо оставить титул для будущей двухстрочной карточки, либо подставлять его вручную
  рядом с `boss.puppeteer`.

### 4.2. Локация `workshop` и интро
- `LevelCatalog`: новый `LevelDef { Id = "workshop", NameKey = "level.workshop", ... }`
  (плюс `.ldtk` и записи в каталоге — это отдельный пасс карт).
- `LevelBuilder.ShowLevelIntro`: в захардкоженный список `hasIntro` добавить `"workshop"`,
  иначе карточка/реплика не покажется. Ключи собираются автоматически:
  `"intro." + id + ".card/.line"` → `intro.workshop.card/line`.
- При повторном входе `HallVoice.OnLevelEnter("workshop")` сам найдёт `voice.enter_workshop`.

### 4.3. Босс Кукловод (`boss.puppeteer`)
Это не только тексты — без правок кода реплики уйдут в дефолт Администратора:
- `GameBalance`: добавить `BossBalance { id = "boss.puppeteer", nameKey = "boss.puppeteer",
  maxPips = 90, ... }` (90 — стартовое HP Кукловода из `docs/07`, §8); спавн —
  `BossPuppet.Spawn(..., "boss.puppeteer")`.
- `CutsceneDirector.BossKey()`: `case "boss.puppeteer": id = "puppeteer";` — иначе `stage/line1/
  line2/player/victory1/victory2` возьмутся из `cutscene.usher.*`.
- `BossPuppet.BossPrefix()` и `HallVoice.BossPrefix()`: аналогичный `case`, иначе
  `parry1`, `player_death`, `intermission` (попап) будут говорить голосом Кристиана.
- `BossPuppet.Die()`: добавить ветку `else if (BossId == "boss.puppeteer") { PuppeteerDefeated =
  true; }` (флаг — аддитивно в `GameSession`/`SaveManager`, версию сейва не ломать) вместо
  общего `BossDefeated` Акта I; в `CutsceneDirector.VictoryRoutine` — свой вызов
  `OnPuppeteerDefeated`, а не `GameBootstrap.OnBossDefeated`.
- `cutscene.puppeteer.player` обязателен: `PlayBossIntro` всегда показывает кадр `"player"`;
  без ключа в субтитре будет `[cutscene.puppeteer.player]`.

### 4.4. Лор мастерской (записки/афиша/программка)
- Записки `workshop.note1..3` и `workshop.poster.*` — для `LorePanel` (как `playbill.*`),
  `workshop.playbill.title/body` — для `Playbill`.
- Тексты самодостаточны: их можно выдавать в любом порядке, каждый — отдельный лист бумаги.
  `note1` перекликается с `box13` (сезон 1893/94), `note3` — с маской Бездушного.

### 4.5. Финал Акта II, титры, тизер
- Поток после победы над Кукловодом: `end2.*` (карточка) → `credits.*` (скролл титров) →
  `outro.act3.teaser` (тизер после титров). Ничего из этого в текущем `CutsceneDirector.PlayEndCard`
  нет — нужен акт-II-путь (новый метод/UI), ключи готовы.
- Музыка: на карточку `end2` — `GameAudio.PlayTheme("theme_act2_finale", 2.5f)` (crossfade 2.5 с,
  приоритет 150); стингер победы `stinger_victory` можно оставить, но для финала акта лучше
  сразу уводить в `theme_act2_finale` (DuckMusic не требуется — тема сама тихая).
- «Ледовый дворец» в тизере — следующий пункт порядка мира по `docs/07` §12 (Мастерская →
  Ледовый дворец) и дверь Мистера Блэка. Если направление Акта III поменяется — правится одно
  значение `outro.act3.teaser`.

### 4.6. GameAudio (музыка Акта II)
- Скопировать `theme_workshop.wav`, `boss_puppeteer.wav`, `theme_act2_finale.wav` из
  `Tools/staging/act2/music/` в `Assets/Game/Resources/Audio/Music/` (имена = id из manifest).
- `GameAudio.ThemeForLevel`: `case "workshop": return "theme_workshop";`
- `GameAudio.ThemeForBoss`: `case "boss.puppeteer": return "boss_puppeteer";`
- `theme_act2_finale` — не через `ThemeForLevel`, а явным `PlayTheme` на карточке/титрах.
- `Assets/Game/Editor/MusicImportSettings.cs` уже ставит PCM / Decompress On Load / Preload off —
  отдельного импортера не нужно. `AudioSource.loop = true` — у всех трёх `loop=true`,
  стык сэмпл-точный (замеры в `music/verification_report.json`).

---

## 5. Что проверить на приёмке

1. **Код:** C#-блоки вставлены как есть и компилируются; экранирование `\"`/`\n` не потеряно;
   в `LocalizationTable` нет дубликатов ключей (все 32 ключа новые).
2. **Сценарий:** `BossKey`/`BossPrefix` (x2) получили ветку `boss.puppeteer`, иначе в бою звучат
   реплики Администратора — главный риск интеграции.
3. **Канон:** Кукловод — заказчик, Кристиан — первая кукла, герой — последняя работа; «нить/заказ/
   сезон/второй звонок»; «детям и куклам вход воспрещён»; софит вместо костра — не нарушено.
4. **Тон:** у Кукловода нет пафоса и злодейских монологов — только счёт, сроки и усталость;
   вежливое «вы». Проверить на озвучке/чтении вслух.
5. **Длина субтитров:** `cutscene.*` — до ~100 символов RU (влезает в 2 строки при 1080p);
   лор-листы и титры — многострочные, это нормально для `LorePanel`/`TextMeshPro`.
6. **Титры:** 5 строк + заголовок; проверить, что `credits.line4` («спасибо») идёт после списка
   актов, а `outro.act3.teaser` — после титров, а не до них.
7. **Демо-пометка:** `end2.body` и `credits.line5` явно говорят, что это демо-фрагмент, — не
   убирать при интеграции.
8. **Существующие ключи не тронуты:** `poster.workshop.*`, `outro.act2.*`, `end.*`,
   `cutscene.usher.*` остались как в Акте I.
9. **Шрифт:** строки содержат «», — , …, ъ, № 000009 — проверить, что TMP-шрифт их содержит
   (в текущей таблице уже есть «», —, …, так что шрифт подходит).

---

## 6. Замечания локализатору (EN)

- `THE PUPPET THEATRE` — так же, как в существующей таблице (`poster.workshop.lore`); не
  «Puppet Theater», чтобы не разъезжаться с каноном афиш.
- Диалоговые кавычки: RU — «ёлочки», EN — прямые `"`, экранированные в C#. Так уже в Акте I.
- Британское написание (`theatre`, `programme`) — как в существующих ключах.
- «client» намеренно, а не «customer»: это тот же «заказчик», что и в афишах («THE CLIENT IS NOT
  NAMED»).
- `ice palace` — рабочий вариант Акта III; при смене названия меняется одна строка.
