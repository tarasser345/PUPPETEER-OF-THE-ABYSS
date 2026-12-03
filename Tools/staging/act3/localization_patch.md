# Акт III + финал — патч локализации (RU / EN)

Пасс локализатора Акта III: **62 новых ключа** для `Assets/Game/Scripts/Core/LocalizationTable.cs`.
Формат таблицы совместим с `Tools/merge_localization_patches.py` (строки `| ключ | RU | EN |`):
значения — **однострочные** (без `\n`), чтобы авто-мердж не экранировал переносы дважды.
Переносы строк между абзацами добавляет код (`CutsceneDirector`) через `Append("\n\n")`.

Ключи `boss.black`, `boss.director`, `end3.*`, `credits2.*`, `level.*`, `intro.*`, `playbill.*`,
`voice.enter_*`, `popup.relic_glasses`, `hint.glasses_door` читают:
`GameBootstrap`, `CutsceneDirector`, `LevelBuilder`, `HallVoice`, `BossPuppet`.

Ниже — таблица (источник для мерджа) и готовые C#-блоки для ручной вставки.
Ключи с `{0}`/`{1}`/`{2}` — только `end3.stats` (формат `string.Format`).

| ключ | RU | EN |
|---|---|---|
| `level.ice` | ЛЕДОВЫЙ ДВОРЕЦ | THE ICE PALACE |
| `level.corridor` | КОРИДОР ВОЗВРАЩЕНИЯ | THE CORRIDOR OF RETURN |
| `level.cabinet` | КАБИНЕТ | THE CABINET |
| `level.ice_cleared` | ЛЕДОВЫЙ ДВОРЕЦ · НИТИ ОБРЕЗАНЫ | THE ICE PALACE · THE STRINGS ARE CUT |
| `intro.ice.card` | ЛЕДОВЫЙ ДВОРЕЦ · АКТ III | THE ICE PALACE · ACT III |
| `intro.ice.line` | МИСТЕР БЛЭК: «Сезон открыт. Гость оставляет у входа всё, что его держит: имя, маску — и нить. И не снимайте очки: в моём зале темно.» | MR. BLACK: "The season is open. A guest leaves at the door everything that holds him: his name, his mask — and his string. And do not take off the glasses: my hall is dark." |
| `intro.corridor.card` | КОРИДОР ВОЗВРАЩЕНИЯ · АКТ III | THE CORRIDOR OF RETURN · ACT III |
| `intro.corridor.line` | ГОЛОС ИЗ ЗАЛА: «Служебный коридор. Сюда куклы возвращаются за кулисы — тем же путём, каким ушли. Не оборачивайтесь: за спиной только ваши же следы.» | VOICE FROM THE HALL: "The service corridor. This is where puppets come backstage — by the same way they left. Do not look back: there are only your own footprints behind you." |
| `intro.cabinet.card` | КАБИНЕТ · ФИНАЛ | THE CABINET · FINALE |
| `intro.cabinet.line` | КУКЛОВОД: «Последний софит я оставил для вас. Садитесь. Мы почти доиграли.» | THE PUPPETEER: "I left the last spotlight on for you. Take a seat. We have almost played it out." |
| `boss.black` | МИСТЕР БЛЭК | MR. BLACK |
| `boss.black.title` | ХОЗЯИН ДВОРЦА | THE HOST OF THE PALACE |
| `boss.director` | КУКЛОВОД · ИСТИННАЯ ФОРМА | THE PUPPETEER · TRUE FORM |
| `boss.director.title` | РЕЖИССЁР БЕЗ МАСКИ | THE DIRECTOR UNMASKED |
| `cutscene.black.stage` | «Прошу. В моём зале не принято стучать — нитями входят без стука.» | "Please. In my hall one does not knock — one enters by string, without knocking." |
| `cutscene.black.player` | «Гость дошёл до первого звонка. Уже редкость.» | "A guest who reaches the first bell. Already a rarity." |
| `cutscene.black.line1` | «Я — Блэк. Держу двери и сезоны. Вы держите нить, которая тянет вас за собой.» | "I am Black. I keep the doors and the seasons. You hold the string that pulls you along." |
| `cutscene.black.line2` | «Очки — не награда. Это ключ: в темноте вы увидите то, что зал прячет от зрителя.» | "The glasses are not a reward. They are a key: in the dark you will see what the hall hides from the audience." |
| `cutscene.black.victory1` | «…Хорошо. Дверь ваша. Я останусь здесь — кто-то же должен открывать сезон.» | "...Very well. The door is yours. I will stay here — someone has to open the season." |
| `cutscene.black.victory2` | «Возьмите очки и идите в Коридор Возвращения. Дворец уже отпустил вас.» | "Take the glasses and go to the Corridor of Return. The palace has already let you go." |
| `cutscene.black.intermission` | «Антракт. Дышите. Двери никуда не денутся.» | "An intermission. Breathe. The doors are not going anywhere." |
| `cutscene.black.parry1` | «Умеете. В этом зале давно не парировали.» | "You know how. No one has parried in this hall for a long time." |
| `cutscene.black.parry2` | «Ещё раз — и я поверю, что вы тот, кем себя считаете.» | "Once more, and I will believe you are who you think you are." |
| `cutscene.black.lowhp` | «Дворец трещит по швам. Продолжайте — я люблю эту часть.» | "The palace is cracking at the seams. Go on — this is my favourite part." |
| `cutscene.black.player_death` | «Занавес. Дворец дождётся следующего гостя — он умеет ждать.» | "Curtain. The palace will wait for the next guest — it knows how to wait." |
| `cutscene.director.stage` | «Вот вы и дошли до кабинета. Репетиция закончена — остался последний дубль.» | "So you have reached the cabinet. The rehearsal is over — only the last take remains." |
| `cutscene.director.player` | «Я снимаю маску не для вас. Просто в ней уже тесно.» | "I am taking off the mask not for you. It has simply become too tight." |
| `cutscene.director.line1` | «Кристиан был первой нитью. Вы — последней. Я держал вас обоих.» | "Christian was the first string. You are the last. I held you both." |
| `cutscene.director.line2` | «Но нить не держит того, кто уже видел, кто её держит.» | "But a string cannot hold the one who has seen who holds it." |
| `cutscene.director.victory1` | «…Свет. Уберите свет. Я не хочу видеть, как вы уходите.» | "...The light. Take the light away. I do not want to see you leave." |
| `cutscene.director.victory2` | «Доиграйте без режиссёра. Так будет честнее.» | "Play it out without a director. That will be fairer." |
| `cutscene.director.intermission` | «Антракт. Последний. Я обещаю.» | "An intermission. The last one. I promise." |
| `cutscene.director.parry1` | «Ножницы у вас в руке. Я вижу. Это мои ножницы.» | "The scissors are in your hand. I can see. They are my scissors." |
| `cutscene.director.parry2` | «Режьте. Я сам оставил вам эту роль.» | "Cut. I left you this role myself." |
| `cutscene.director.lowhp` | «Досмотрите до конца. Я досмотрю тоже.» | "Watch it to the end. I will watch too." |
| `cutscene.director.player_death` | «Занавес. Куклу поднимут. Роль перепишут. Сезон продолжится.» | "Curtain. The puppet will be raised. The role will be rewritten. The season will go on." |
| `playbill.ice.title` | ПРОГРАММКА · ЛЕДОВЫЙ ДВОРЕЦ | PLAYBILL · THE ICE PALACE |
| `playbill.ice.body` | ЛЕДОВЫЙ ДВОРЕЦ · ПРОГРАММА СЕЗОНА. Гостям выдаются очки: без них зал кажется пустым, а с ними — слишком полным. Мистер Блэк принимает заказы на двери, сезоны и роли; оплата — душами, возврат невозможен. В конце сезона дворец сам выбирает, кто уйдёт через его дверь. Детям и куклам вход воспрещён: они не переживут примерки. Внизу рукой хозяина: «Дверь — это не выход. Дверь — это роль, которую вы согласились сыграть.» | THE ICE PALACE · THE SEASON'S PROGRAMME. Guests are given glasses: without them the hall seems empty, with them — too full. Mr. Black takes orders for doors, seasons and roles; paid in souls, no refunds. At the end of the season the palace itself chooses who leaves through its door. Children and puppets are not admitted: they will not survive the fitting. At the bottom, in the host's hand: "A door is not an exit. A door is a role you agreed to play." |
| `playbill.corridor.title` | ПРОГРАММКА · КОРИДОР ВОЗВРАЩЕНИЯ | PLAYBILL · THE CORRIDOR OF RETURN |
| `playbill.corridor.body` | КОРИДОР ВОЗВРАЩЕНИЯ · СЛУЖЕБНЫЙ ПРОХОД. Здесь куклы возвращаются за кулисы — тем же путём, каким ушли когда-то. Афиши на стенах не менялись с прошлого сезона: имя стёрто, роль осталась. В конце коридора — дверь режиссёра; её открывают не ключом, а тем, что вы согласились доиграть. Внизу приписка: «Возвращаются все. Вопрос лишь, с чем.» | THE CORRIDOR OF RETURN · SERVICE PASSAGE. This is where puppets come backstage — by the same way they once left. The posters on the walls have not changed since last season: the name is erased, the role remains. At the end of the corridor is the director's door; it is opened not with a key, but with your agreement to play it out. At the bottom: "Everyone returns. The only question is with what." |
| `end3.title` | ФИНАЛ · ПОСЛЕДНИЙ ЗВОНОК | FINALE · THE LAST BELL |
| `end3.body` | Свет погас. Занавес остался поднятым: в этом театре его так и не научились опускать. Кукловод смотрит на вас последними глазами — и в них впервые нет нити. | The light has gone out. The curtain stayed raised: this theatre never learned how to lower it. The Puppeteer looks at you with his last eyes — and for the first time there is no string in them. |
| `end3.stats` | Душ собрано: {0}   ·   смертей: {1}   ·   секретов: {2}/4 | Souls gathered: {0}   ·   deaths: {1}   ·   secrets: {2}/4 |
| `end3.line_bosses` | Все нити этого сезона обрезаны. | Every string of this season has been cut. |
| `end3.line_shadow` | Тень за софитами больше не дышит вам в затылок. | The shadow behind the spotlights no longer breathes down your neck. |
| `end3.epilogue.title` | ЭПИЛОГ · ПУСТОЙ ЗАЛ | EPILOGUE · THE EMPTY HALL |
| `end3.epilogue.body` | Вы вышли через служебную дверь. Зал остался ждать следующего сезона и следующего имени. Где-то за кулисами Кристиан пересчитывает души и делает вид, что не заметил, как вы ушли. | You left through the service door. The hall stayed to wait for the next season and the next name. Somewhere backstage Christian is counting souls and pretending he did not notice you leave. |
| `end3.true.title` | ЭПИЛОГ · ИСТИННЫЙ ЗРИТЕЛЬ | EPILOGUE · THE TRUE SPECTATOR |
| `end3.true.body` | Книга зала дописана до последней страницы: все роли сыграны, все секреты раскрыты, все нити обрезаны — включая вашу. Занавес опускается сам. В пустом зале кто-то один хлопает: Кристиан. Он знал, что девятый дойдёт. | The hall's book is written to its last page: every role played, every secret found, every string cut — including yours. The curtain lowers by itself. In the empty hall one pair of hands applauds: Christian. He knew the ninth would make it. |
| `credits2.title` | КУКЛОВОДЫ БЕЗДНЫ | PUPPETEERS OF THE ABYSS |
| `credits2.line1` | АКТ I · ПЫЛЬ И НИТИ | ACT I · DUST AND STRINGS |
| `credits2.line2` | АКТ II · КУКОЛЬНАЯ МАСТЕРСКАЯ | ACT II · THE PUPPET WORKSHOP |
| `credits2.line3` | АКТ III · ЛЕДОВЫЙ ДВОРЕЦ | ACT III · THE ICE PALACE |
| `credits2.line4` | Заказчик найден. Нити обрезаны. Зал пуст. | The client is found. The strings are cut. The hall is empty. |
| `credits2.line5` | Спасибо, что досмотрели до последнего звонка. | Thank you for staying until the last bell. |
| `credits2.line6` | ТОМ II · КОРИДОР ВОЗВРАЩЕНИЯ | VOLUME II · THE CORRIDOR OF RETURN |
| `credits2.line7` | продолжение следует | to be continued |
| `voice.enter_ice` | ГОЛОС ИЗ ЗАЛА: «Ледовый дворец. Здесь куклы не танцуют — они ждут сезона.» | VOICE FROM THE HALL: "The Ice Palace. Puppets do not dance here — they wait for the season." |
| `voice.enter_corridor` | ГОЛОС ИЗ ЗАЛА: «Коридор Возвращения. Каждый сюда возвращается — вопрос лишь, с чем.» | VOICE FROM THE HALL: "The Corridor of Return. Everyone comes back here — the only question is with what." |
| `voice.enter_cabinet` | ГОЛОС ИЗ ЗАЛА: «Кабинет. Здесь не играют — здесь решают, кто играл.» | VOICE FROM THE HALL: "The Cabinet. Here they do not play — here they decide who played." |
| `popup.relic_glasses` | РЕЛИКВИЯ ПОЛУЧЕНА · ОЧКИ МИСТЕРА БЛЭКА | RELIC ACQUIRED · MR. BLACK'S GLASSES |
| `hint.glasses_door` | Дверь в Коридор Возвращения открыта | The door to the Corridor of Return is open |

Итого: **62 ключа**. Все значения — одна строка; кавычки в C#-блоках экранированы (`\"`),
в RU используются «ёлочки», поэтому экранирование не требуется.

---

## Готовые C#-строки для `LocalizationTable.Ru`

Вставить в словарь `Ru` (рядом с блоком `// --- Акт II ---`).

```csharp
            // === АКТ III · ЛЕДОВЫЙ ДВОРЕЦ + ФИНАЛ (RU) ===
            { "level.ice", "ЛЕДОВЫЙ ДВОРЕЦ" },
            { "level.corridor", "КОРИДОР ВОЗВРАЩЕНИЯ" },
            { "level.cabinet", "КАБИНЕТ" },
            { "level.ice_cleared", "ЛЕДОВЫЙ ДВОРЕЦ · НИТИ ОБРЕЗАНЫ" },
            { "intro.ice.card", "ЛЕДОВЫЙ ДВОРЕЦ · АКТ III" },
            { "intro.ice.line", "МИСТЕР БЛЭК: «Сезон открыт. Гость оставляет у входа всё, что его держит: имя, маску — и нить. И не снимайте очки: в моём зале темно.»" },
            { "intro.corridor.card", "КОРИДОР ВОЗВРАЩЕНИЯ · АКТ III" },
            { "intro.corridor.line", "ГОЛОС ИЗ ЗАЛА: «Служебный коридор. Сюда куклы возвращаются за кулисы — тем же путём, каким ушли. Не оборачивайтесь: за спиной только ваши же следы.»" },
            { "intro.cabinet.card", "КАБИНЕТ · ФИНАЛ" },
            { "intro.cabinet.line", "КУКЛОВОД: «Последний софит я оставил для вас. Садитесь. Мы почти доиграли.»" },
            { "boss.black", "МИСТЕР БЛЭК" },
            { "boss.black.title", "ХОЗЯИН ДВОРЦА" },
            { "boss.director", "КУКЛОВОД · ИСТИННАЯ ФОРМА" },
            { "boss.director.title", "РЕЖИССЁР БЕЗ МАСКИ" },
            { "cutscene.black.stage", "«Прошу. В моём зале не принято стучать — нитями входят без стука.»" },
            { "cutscene.black.player", "«Гость дошёл до первого звонка. Уже редкость.»" },
            { "cutscene.black.line1", "«Я — Блэк. Держу двери и сезоны. Вы держите нить, которая тянет вас за собой.»" },
            { "cutscene.black.line2", "«Очки — не награда. Это ключ: в темноте вы увидите то, что зал прячет от зрителя.»" },
            { "cutscene.black.victory1", "«…Хорошо. Дверь ваша. Я останусь здесь — кто-то же должен открывать сезон.»" },
            { "cutscene.black.victory2", "«Возьмите очки и идите в Коридор Возвращения. Дворец уже отпустил вас.»" },
            { "cutscene.black.intermission", "«Антракт. Дышите. Двери никуда не денутся.»" },
            { "cutscene.black.parry1", "«Умеете. В этом зале давно не парировали.»" },
            { "cutscene.black.parry2", "«Ещё раз — и я поверю, что вы тот, кем себя считаете.»" },
            { "cutscene.black.lowhp", "«Дворец трещит по швам. Продолжайте — я люблю эту часть.»" },
            { "cutscene.black.player_death", "«Занавес. Дворец дождётся следующего гостя — он умеет ждать.»" },
            { "cutscene.director.stage", "«Вот вы и дошли до кабинета. Репетиция закончена — остался последний дубль.»" },
            { "cutscene.director.player", "«Я снимаю маску не для вас. Просто в ней уже тесно.»" },
            { "cutscene.director.line1", "«Кристиан был первой нитью. Вы — последней. Я держал вас обоих.»" },
            { "cutscene.director.line2", "«Но нить не держит того, кто уже видел, кто её держит.»" },
            { "cutscene.director.victory1", "«…Свет. Уберите свет. Я не хочу видеть, как вы уходите.»" },
            { "cutscene.director.victory2", "«Доиграйте без режиссёра. Так будет честнее.»" },
            { "cutscene.director.intermission", "«Антракт. Последний. Я обещаю.»" },
            { "cutscene.director.parry1", "«Ножницы у вас в руке. Я вижу. Это мои ножницы.»" },
            { "cutscene.director.parry2", "«Режьте. Я сам оставил вам эту роль.»" },
            { "cutscene.director.lowhp", "«Досмотрите до конца. Я досмотрю тоже.»" },
            { "cutscene.director.player_death", "«Занавес. Куклу поднимут. Роль перепишут. Сезон продолжится.»" },
            { "playbill.ice.title", "ПРОГРАММКА · ЛЕДОВЫЙ ДВОРЕЦ" },
            { "playbill.ice.body", "ЛЕДОВЫЙ ДВОРЕЦ · ПРОГРАММА СЕЗОНА. Гостям выдаются очки: без них зал кажется пустым, а с ними — слишком полным. Мистер Блэк принимает заказы на двери, сезоны и роли; оплата — душами, возврат невозможен. В конце сезона дворец сам выбирает, кто уйдёт через его дверь. Детям и куклам вход воспрещён: они не переживут примерки. Внизу рукой хозяина: «Дверь — это не выход. Дверь — это роль, которую вы согласились сыграть.»" },
            { "playbill.corridor.title", "ПРОГРАММКА · КОРИДОР ВОЗВРАЩЕНИЯ" },
            { "playbill.corridor.body", "КОРИДОР ВОЗВРАЩЕНИЯ · СЛУЖЕБНЫЙ ПРОХОД. Здесь куклы возвращаются за кулисы — тем же путём, каким ушли когда-то. Афиши на стенах не менялись с прошлого сезона: имя стёрто, роль осталась. В конце коридора — дверь режиссёра; её открывают не ключом, а тем, что вы согласились доиграть. Внизу приписка: «Возвращаются все. Вопрос лишь, с чем.»" },
            { "end3.title", "ФИНАЛ · ПОСЛЕДНИЙ ЗВОНОК" },
            { "end3.body", "Свет погас. Занавес остался поднятым: в этом театре его так и не научились опускать. Кукловод смотрит на вас последними глазами — и в них впервые нет нити." },
            { "end3.stats", "Душ собрано: {0}   ·   смертей: {1}   ·   секретов: {2}/4" },
            { "end3.line_bosses", "Все нити этого сезона обрезаны." },
            { "end3.line_shadow", "Тень за софитами больше не дышит вам в затылок." },
            { "end3.epilogue.title", "ЭПИЛОГ · ПУСТОЙ ЗАЛ" },
            { "end3.epilogue.body", "Вы вышли через служебную дверь. Зал остался ждать следующего сезона и следующего имени. Где-то за кулисами Кристиан пересчитывает души и делает вид, что не заметил, как вы ушли." },
            { "end3.true.title", "ЭПИЛОГ · ИСТИННЫЙ ЗРИТЕЛЬ" },
            { "end3.true.body", "Книга зала дописана до последней страницы: все роли сыграны, все секреты раскрыты, все нити обрезаны — включая вашу. Занавес опускается сам. В пустом зале кто-то один хлопает: Кристиан. Он знал, что девятый дойдёт." },
            { "credits2.title", "КУКЛОВОДЫ БЕЗДНЫ" },
            { "credits2.line1", "АКТ I · ПЫЛЬ И НИТИ" },
            { "credits2.line2", "АКТ II · КУКОЛЬНАЯ МАСТЕРСКАЯ" },
            { "credits2.line3", "АКТ III · ЛЕДОВЫЙ ДВОРЕЦ" },
            { "credits2.line4", "Заказчик найден. Нити обрезаны. Зал пуст." },
            { "credits2.line5", "Спасибо, что досмотрели до последнего звонка." },
            { "credits2.line6", "ТОМ II · КОРИДОР ВОЗВРАЩЕНИЯ" },
            { "credits2.line7", "продолжение следует" },
            { "voice.enter_ice", "ГОЛОС ИЗ ЗАЛА: «Ледовый дворец. Здесь куклы не танцуют — они ждут сезона.»" },
            { "voice.enter_corridor", "ГОЛОС ИЗ ЗАЛА: «Коридор Возвращения. Каждый сюда возвращается — вопрос лишь, с чем.»" },
            { "voice.enter_cabinet", "ГОЛОС ИЗ ЗАЛА: «Кабинет. Здесь не играют — здесь решают, кто играл.»" },
            { "popup.relic_glasses", "РЕЛИКВИЯ ПОЛУЧЕНА · ОЧКИ МИСТЕРА БЛЭКА" },
            { "hint.glasses_door", "Дверь в Коридор Возвращения открыта" },
```

---

## Готовые C#-строки для `LocalizationTable.En`

```csharp
            // === ACT III · THE ICE PALACE + FINALE (EN) ===
            { "level.ice", "THE ICE PALACE" },
            { "level.corridor", "THE CORRIDOR OF RETURN" },
            { "level.cabinet", "THE CABINET" },
            { "level.ice_cleared", "THE ICE PALACE · THE STRINGS ARE CUT" },
            { "intro.ice.card", "THE ICE PALACE · ACT III" },
            { "intro.ice.line", "MR. BLACK: \"The season is open. A guest leaves at the door everything that holds him: his name, his mask — and his string. And do not take off the glasses: my hall is dark.\"" },
            { "intro.corridor.card", "THE CORRIDOR OF RETURN · ACT III" },
            { "intro.corridor.line", "VOICE FROM THE HALL: \"The service corridor. This is where puppets come backstage — by the same way they left. Do not look back: there are only your own footprints behind you.\"" },
            { "intro.cabinet.card", "THE CABINET · FINALE" },
            { "intro.cabinet.line", "THE PUPPETEER: \"I left the last spotlight on for you. Take a seat. We have almost played it out.\"" },
            { "boss.black", "MR. BLACK" },
            { "boss.black.title", "THE HOST OF THE PALACE" },
            { "boss.director", "THE PUPPETEER · TRUE FORM" },
            { "boss.director.title", "THE DIRECTOR UNMASKED" },
            { "cutscene.black.stage", "\"Please. In my hall one does not knock — one enters by string, without knocking.\"" },
            { "cutscene.black.player", "\"A guest who reaches the first bell. Already a rarity.\"" },
            { "cutscene.black.line1", "\"I am Black. I keep the doors and the seasons. You hold the string that pulls you along.\"" },
            { "cutscene.black.line2", "\"The glasses are not a reward. They are a key: in the dark you will see what the hall hides from the audience.\"" },
            { "cutscene.black.victory1", "\"...Very well. The door is yours. I will stay here — someone has to open the season.\"" },
            { "cutscene.black.victory2", "\"Take the glasses and go to the Corridor of Return. The palace has already let you go.\"" },
            { "cutscene.black.intermission", "\"An intermission. Breathe. The doors are not going anywhere.\"" },
            { "cutscene.black.parry1", "\"You know how. No one has parried in this hall for a long time.\"" },
            { "cutscene.black.parry2", "\"Once more, and I will believe you are who you think you are.\"" },
            { "cutscene.black.lowhp", "\"The palace is cracking at the seams. Go on — this is my favourite part.\"" },
            { "cutscene.black.player_death", "\"Curtain. The palace will wait for the next guest — it knows how to wait.\"" },
            { "cutscene.director.stage", "\"So you have reached the cabinet. The rehearsal is over — only the last take remains.\"" },
            { "cutscene.director.player", "\"I am taking off the mask not for you. It has simply become too tight.\"" },
            { "cutscene.director.line1", "\"Christian was the first string. You are the last. I held you both.\"" },
            { "cutscene.director.line2", "\"But a string cannot hold the one who has seen who holds it.\"" },
            { "cutscene.director.victory1", "\"...The light. Take the light away. I do not want to see you leave.\"" },
            { "cutscene.director.victory2", "\"Play it out without a director. That will be fairer.\"" },
            { "cutscene.director.intermission", "\"An intermission. The last one. I promise.\"" },
            { "cutscene.director.parry1", "\"The scissors are in your hand. I can see. They are my scissors.\"" },
            { "cutscene.director.parry2", "\"Cut. I left you this role myself.\"" },
            { "cutscene.director.lowhp", "\"Watch it to the end. I will watch too.\"" },
            { "cutscene.director.player_death", "\"Curtain. The puppet will be raised. The role will be rewritten. The season will go on.\"" },
            { "playbill.ice.title", "PLAYBILL · THE ICE PALACE" },
            { "playbill.ice.body", "THE ICE PALACE · THE SEASON'S PROGRAMME. Guests are given glasses: without them the hall seems empty, with them — too full. Mr. Black takes orders for doors, seasons and roles; paid in souls, no refunds. At the end of the season the palace itself chooses who leaves through its door. Children and puppets are not admitted: they will not survive the fitting. At the bottom, in the host's hand: \"A door is not an exit. A door is a role you agreed to play.\"" },
            { "playbill.corridor.title", "PLAYBILL · THE CORRIDOR OF RETURN" },
            { "playbill.corridor.body", "THE CORRIDOR OF RETURN · SERVICE PASSAGE. This is where puppets come backstage — by the same way they once left. The posters on the walls have not changed since last season: the name is erased, the role remains. At the end of the corridor is the director's door; it is opened not with a key, but with your agreement to play it out. At the bottom: \"Everyone returns. The only question is with what.\"" },
            { "end3.title", "FINALE · THE LAST BELL" },
            { "end3.body", "The light has gone out. The curtain stayed raised: this theatre never learned how to lower it. The Puppeteer looks at you with his last eyes — and for the first time there is no string in them." },
            { "end3.stats", "Souls gathered: {0}   ·   deaths: {1}   ·   secrets: {2}/4" },
            { "end3.line_bosses", "Every string of this season has been cut." },
            { "end3.line_shadow", "The shadow behind the spotlights no longer breathes down your neck." },
            { "end3.epilogue.title", "EPILOGUE · THE EMPTY HALL" },
            { "end3.epilogue.body", "You left through the service door. The hall stayed to wait for the next season and the next name. Somewhere backstage Christian is counting souls and pretending he did not notice you leave." },
            { "end3.true.title", "EPILOGUE · THE TRUE SPECTATOR" },
            { "end3.true.body", "The hall's book is written to its last page: every role played, every secret found, every string cut — including yours. The curtain lowers by itself. In the empty hall one pair of hands applauds: Christian. He knew the ninth would make it." },
            { "credits2.title", "PUPPETEERS OF THE ABYSS" },
            { "credits2.line1", "ACT I · DUST AND STRINGS" },
            { "credits2.line2", "ACT II · THE PUPPET WORKSHOP" },
            { "credits2.line3", "ACT III · THE ICE PALACE" },
            { "credits2.line4", "The client is found. The strings are cut. The hall is empty." },
            { "credits2.line5", "Thank you for staying until the last bell." },
            { "credits2.line6", "VOLUME II · THE CORRIDOR OF RETURN" },
            { "credits2.line7", "to be continued" },
            { "voice.enter_ice", "VOICE FROM THE HALL: \"The Ice Palace. Puppets do not dance here — they wait for the season.\"" },
            { "voice.enter_corridor", "VOICE FROM THE HALL: \"The Corridor of Return. Everyone comes back here — the only question is with what.\"" },
            { "voice.enter_cabinet", "VOICE FROM THE HALL: \"The Cabinet. Here they do not play — here they decide who played.\"" },
            { "popup.relic_glasses", "RELIC ACQUIRED · MR. BLACK'S GLASSES" },
            { "hint.glasses_door", "The door to the Corridor of Return is open" },
```

---

## Как вливать

1. Быстро: `python Tools/merge_localization_patches.py` (dry-run) → `--apply`.
   Таблица выше совместима с его парсером (`| ключ | RU | EN |`).
2. Вручную: вставить C#-блоки (`Ru` — рядом с блоком Акта II, `En` — в конец EN-словаря).
3. Проверка паритета: `python Tools/check_localization.py --strict`
   и `python Tools/staging/act3/validate_texts.py`.

**Внимание (риск мерджера):** `merge_localization_patches.py::csharp_escape` экранирует `\`
до `\\`; поэтому в таблице намеренно нет `\n` — все значения однострочные. Если в патч
понадобится вернуть перенос строки, сначала поправьте `csharp_escape` (разворачивать
`\n` в реальный перевод строки до экранирования) — иначе в игре появится литерал `\n`.
