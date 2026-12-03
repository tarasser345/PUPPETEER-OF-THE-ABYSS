# Патч локализации: карта зала (WorldMap)

Статус: подготовлен map-agent, **в LocalizationTable.cs агентом не вливался** (по ТЗ это делает root).
Формат: `| ключ | RU | EN |`. Все ключи новые, конфликтов с существующей таблицей нет.

Зависимости от патча act3-agent (не дублируются здесь, root вливает вместе):
* `boss.black`, `boss.director` — имена боссов Акта III для строки «БОСС» на карте;
* id уровней `ice`, `corridor`, `cabinet` должны появиться в `VisitedLevels` (LevelBuilder), иначе комнаты Акта III
  на карте будут отображаться тусклыми («не открыто») — это безопасное поведение.

## Таблица

| ключ | RU | EN |
| --- | --- | --- |
| ui.map | КАРТА | MAP |
| map.title | КАРТА ЗАЛА | THE HALL MAP |
| map.subtitle | ПЛАН ТЕАТРА · СЕЗОН 1904/05 | THEATRE FLOOR PLAN · SEASON 1904/05 |
| map.act1 | АКТ I · ПРЕДСТАВЛЕНИЕ | ACT I · THE PERFORMANCE |
| map.act2 | АКТ II · МАСТЕРСКАЯ | ACT II · THE WORKSHOP |
| map.act3 | АКТ III · ФИНАЛ | ACT III · THE FINALE |
| map.status.current | ВЫ ЗДЕСЬ | YOU ARE HERE |
| map.status.visited | ПОСЕЩЕНО | VISITED |
| map.status.unknown | НЕ ОТКРЫТО | UNCHARTED |
| map.status.boss_down | БОСС ПОВЕРЖЕН | BOSS DEFEATED |
| map.status.boss_waiting | БОСС ЖДЁТ | BOSS WAITS |
| map.status.secret | СЕКРЕТ | SECRET |
| map.status.trial_cleared | ИСПЫТАНИЕ ПРОЙДЕНО | TRIAL CLEARED |
| map.info.description | ОПИСАНИЕ | DESCRIPTION |
| map.info.next | ЧТО ДАЛЬШЕ | WHAT NEXT |
| map.info.details | ПОДРОБНЕЕ | MORE |
| map.info.details_hint | Enter — прочитать подробнее | Enter — read more |
| map.info.unknown | Комната ещё не открыта. Зал не показывает то, чего вы ещё не сыграли. | This room is not open yet. The hall does not show what you have not played. |
| map.info.unknown_next | Сначала дойдите до этой комнаты. | Reach this room first. |
| map.info.boss | БОСС | BOSS |
| map.info.relic | РЕЛИКВИЯ | RELIC |
| map.info.secret | СЕКРЕТ | SECRET |
| map.info.trial | ИСПЫТАНИЕ | TRIAL |
| map.state.down | повержен | defeated |
| map.state.waiting | ждёт | waiting |
| map.state.found | получена | obtained |
| map.state.not_found | не найдена | not found |
| map.state.cleared | пройдено | cleared |
| map.state.not_cleared | не пройдено | not cleared |
| map.legend.title | ЛЕГЕНДА | LEGEND |
| map.legend.current | ВЫ ЗДЕСЬ | YOU ARE HERE |
| map.legend.boss | БОСС | BOSS |
| map.legend.secret | СЕКРЕТ | SECRET |
| map.legend.unknown | НЕ ОТКРЫТО | UNCHARTED |
| map.legend.path | ПРОХОД | PASSAGE |
| map.stats.title | ЛЕТОПИСЬ ЗАБЕГА | RUN RECORD |
| map.stats.bosses | Боссы {0}/{1} | Bosses {0}/{1} |
| map.stats.secrets | Секреты {0}/{1} | Secrets {0}/{1} |
| map.stats.relics | Реликвии {0}/{1} | Relics {0}/{1} |
| map.stats.deaths | Смерти {0} | Deaths {0} |
| map.stats.souls | Души {0} | Souls {0} |
| map.hint.controls | WASD / стрелки — выбор · Enter — подробнее · мышь — клик · M / Esc / B — закрыть | WASD / arrows — select · Enter — more · mouse — click · M / Esc / B — close |
| map.hint.open | M — карта зала | M — hall map |
| map.room.tutorial.name | СКЛАД | THE STOCKROOM |
| map.room.tutorial.desc | Склад декораций за кулисами: пыльные ящики, старый реквизит, забытые куклы. Здесь герой просыпается и учится держать нить. | The prop store behind the curtain: dusty crates, old scenery, forgotten puppets. Here the hero wakes and learns to hold the string. |
| map.room.tutorial.next | Дверь справа ведёт в Фойе. Потренируйтесь на манекене, пока зал не начал считать. | The door on the right leads to the Foyer. Practise on the dummy while the hall is still keeping count. |
| map.room.tutorial.more | На ящике мелом выведено: «Не подписывай первую куклу. Пусть думает, что просто работает». | Chalk on a crate reads: "Do not sign the first puppet. Let it think it simply works." |
| map.room.foyer.name | ФОЙЕ | THE FOYER |
| map.room.foyer.desc | Сердце театра: стойка регистрации, двери в залы, потухшая люстра. Здесь ждёт Администратор Кристиан. | The heart of the theatre: the reception desk, doors to the halls, a dead chandelier. Administrator Christian waits here. |
| map.room.foyer.next | Победите Администратора на пустой сцене — после этого откроются Опера, Цирк и комната испытаний. | Defeat the Administrator on the empty stage — then the Opera, the Circus and the trial room will open. |
| map.room.foyer.more | Кристиан считает души и помнит всех, кто уже выходил на эти подмостки. Он не любит, когда его путают с мебелью. | Christian counts souls and remembers everyone who has stepped onto these boards. He dislikes being mistaken for furniture. |
| map.room.opera.name | ОПЕРА | THE OPERA |
| map.room.opera.desc | Красный бархат, ложи для глухих, партитура из пауз. Хранитель театра Рихтер репетирует финал, которого не было. | Red velvet, boxes for the deaf, a score made of rests. Richter, the Keeper of the Theatre, rehearses a finale that never happened. |
| map.room.opera.next | Ищите занавес в глубине зала: за ним и секрет, и путь к Рихтеру. Разбитый монокль откроет дверь в Цирк. | Look for the curtain deep in the hall: behind it lie both a secret and the way to Richter. The cracked monocle will open the door to the Circus. |
| map.room.opera.more | Программка уверяет: «Дышите тише — партитура слушает». Она не врёт: паузы здесь играют громче нот. | The playbill insists: "Breathe quietly — the score is listening." It does not lie: here rests play louder than notes. |
| map.room.circus.name | ЦИРК | THE CIRCUS |
| map.room.circus.desc | Арена в опилках и пустые трибуны. Омерзительный Бонни даёт финальный номер акта — и не собирается уходить на поклон. | A sawdust arena and empty stands. The Vile Bonnie gives the act's final number — and has no intention of taking a bow. |
| map.room.circus.next | Пройдите к арене через шатёр. После победы над Бонни откроется дверь в Кукольную мастерскую. | Cross the tent to the arena. After Bonnie falls, the door to the Puppet Workshop will open. |
| map.room.circus.more | Детский смех в цирке стихает ровно тогда, когда вы перестаёте смеяться. Это не совпадение, это реприза. | The child's laughter in the Circus fades exactly when yours does. Not a coincidence — a punchline. |
| map.room.trial.name | ИСПЫТАНИЕ | THE TRIAL |
| map.room.trial.desc | Комната испытаний: зал ставит на игрока и проверяет, умеет ли он парировать чужую волю. Никаких боссов — только вы и правила. | The trial room: the hall bets on the player and checks whether he can parry another's will. No bosses — only you and the rules. |
| map.room.trial.next | Пройдите испытание целиком. Награда ждёт между софитами, а зал запомнит ставку. | Clear the trial in full. The reward waits between the spotlights, and the hall will remember its bet. |
| map.room.trial.more | Зал всегда ставит на вас. И всегда знает исход. В этом и состоит испытание. | The hall always bets on you. And always knows the outcome. That is the trial. |
| map.room.workshop.name | МАСТЕРСКАЯ | THE WORKSHOP |
| map.room.workshop.desc | Мастерская Кукловода: верстаки, мотки нитей, незаконченные лица. Заказчик так и не назван, но он уже ждёт. | The Puppeteer's workshop: benches, spools of string, unfinished faces. The client was never named — but he is already waiting. |
| map.room.workshop.next | Победите Кукловода, и занавес Акта II поднимется на Ледовый дворец. | Defeat the Puppeteer and the Act II curtain will rise on the Ice Palace. |
| map.room.workshop.more | «Не трогайте недоделанное. Оно ещё не решило, чьё» — записка на верстаке. Подпись стёрта. | "Do not touch the unfinished. It has not yet decided whose it is" — a note on the bench. The signature is erased. |
| map.room.ice.name | ЛЕДОВЫЙ ДВОРЕЦ | THE ICE PALACE |
| map.room.ice.desc | Холодные подмостки, шипы из льда и пустой партер. Мистер Блэк хранит здесь Очки — единственную линзу, которая видит паузу. | Cold boards, spikes of ice and an empty parterre. Mr. Black keeps the Glasses here — the only lens that can see a rest. |
| map.room.ice.next | Победите Мистера Блэка и заберите Очки. Они откроют Коридор Возвращения. | Defeat Mr. Black and take the Glasses. They will open the Corridor of Return. |
| map.room.ice.more | Очки не исправляют зрение. Они показывают, сколько осталось до паузы, — и кто её держит. | The Glasses do not correct your sight. They show how much is left until the rest — and who is holding it. |
| map.room.corridor.name | КОРИДОР ВОЗВРАЩЕНИЯ | THE CORRIDOR OF RETURN |
| map.room.corridor.desc | Служебный проход, где эхо идёт впереди героя. Элитная стража Акта III и последний коридор перед Кабинетом. | A service passage where the echo walks ahead of the hero. Act III's elite guard and the last corridor before the Cabinet. |
| map.room.corridor.next | Идите к Кабинету. За последней дверью ждёт Истинная форма Кукловода. | Go to the Cabinet. Behind the last door waits the Puppeteer's True Form. |
| map.room.corridor.more | В Коридоре нельзя вернуться назад — только дойти. Так устроена честная сцена. | In the Corridor you cannot turn back — only arrive. That is how an honest stage is built. |
| map.room.cabinet.name | КАБИНЕТ | THE CABINET |
| map.room.cabinet.desc | Кабинет заказчика: стол, титры, эпилог. Здесь Кукловод снимает маску — и становится тем, кому аплодирует зал. | The client's cabinet: a desk, the credits, the epilogue. Here the Puppeteer takes off the mask — and becomes the one the hall applauds. |
| map.room.cabinet.next | Победите Кукловода в Истинной форме. После титров занавес опустится — и поднимется снова. | Defeat the Puppeteer's True Form. After the credits the curtain will fall — and rise again. |
| map.room.cabinet.more | Здесь решается, кому достанутся аплодисменты: кукле, кукловоду или залу. Ответ записан в программке. | Here it is decided who gets the applause: the puppet, the puppeteer, or the hall. The answer is printed in the playbill. |

## Замечания по интеграции

1. `ui.map` вставляется в `PauseMenu.menuKeys` (6-й пункт меню «Карта») — сам патч только тексты.
2. `map.hint.open` показывается Hud-ом в правом нижнем углу первые ~10 секунд забега.
3. Строка боссов берёт имена из существующих `boss.usher`, `boss.richter`, `boss.bonnie`, `boss.puppeteer`
   и из act3-ключей `boss.black`, `boss.director`.
4. Если merge не выполнен, `L.T` вернёт `[ключ]` — карта продолжит работать, но тексты будут служебными.
