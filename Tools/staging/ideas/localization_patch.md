# Патч локализации — «Архив зала» / бестиарий / статистика забега

Владелец: ideas-agent (раунд 2). `LocalizationTable.cs` намеренно не редактировался.
Формат — markdown-таблица `| key | RU | EN |` для `python Tools/merge_localization_patches.py --apply`.

Примечания по слиянию:
- Ключи `boss.black`, `boss.director`, `level.ice`, `level.cabinet` может добавить act3-agent;
  здесь лежат только безопасные фолбэки `bestiary.boss.*.name` / `bestiary.level.*` на случай,
  если панель откроют до слияния патча Акта III.
- Тексты записей — 1–2 абзаца: две соседние строки в карточке разделяются пустой строкой
  (см. ключи `*.lore2`), поэтому переносы `\n` в таблице не нужны.
- В тексте нет символа `|`, чтобы не ломать разбор таблицы.

| key | RU | EN |
| --- | --- | --- |
| kris.opt.archive | Архив зала | The Hall's Archive |
| book.line.archive | Архив зала: внесено {0} из {1} записей. | The hall's archive: {0} of {1} entries recorded. |
| bestiary.title | АРХИВ ЗАЛА | THE HALL'S ARCHIVE |
| bestiary.subtitle | ОПИСЬ КУКОЛ И РОЛЕЙ · СЕЗОН НЕ ОБЪЯВЛЕН | A REGISTER OF PUPPETS AND ROLES · THE SEASON IS NOT ANNOUNCED |
| bestiary.hint | W/S — выбор · Tab / 1–3 — вкладки · мышь — листать · B / E / Esc — закрыть | W/S — select · Tab / 1–3 — tabs · mouse — scroll · B / E / Esc — close |
| bestiary.progress | АРХИВ: {0} / {1} | ARCHIVE: {0} / {1} |
| bestiary.list.empty | В этой описи пока пусто. | This register is still empty. |
| bestiary.tab.enemies | ВРАГИ | ENEMIES |
| bestiary.tab.bosses | БОССЫ | BOSSES |
| bestiary.tab.run | ЗАБЕГ | THE RUN |
| bestiary.lore.label | ЗАПИСЬ | RECORD |
| bestiary.tactic.label | ТАКТИКА | TACTICS |
| bestiary.weak.label | СЛАБОСТИ | WEAKNESSES |
| bestiary.meta.enemy | ЛОКАЦИЯ: {0} · РОЛЬ: {1} · HP {2} · УРОН {3} · ДУШИ {4} | LOCATION: {0} · ROLE: {1} · HP {2} · DAMAGE {3} · SOULS {4} |
| bestiary.meta.boss | ЛОКАЦИЯ: {0} · РОЛЬ: {1} · HP {2} | LOCATION: {0} · ROLE: {1} · HP {2} |
| bestiary.meta.souls | ДУШИ: {0} | SOULS: {0} |
| bestiary.hp_unknown | — | — |
| bestiary.kills | УБИЙСТВ: {0} | KILLS: {0} |
| bestiary.attempts | ПОПЫТОК: {0} | ATTEMPTS: {0} |
| bestiary.deaths_level | ПАДЕНИЙ НА ЛОКАЦИИ: {0} | FALLS IN THIS PLACE: {0} |
| bestiary.status.defeated | ПОБЕЖДЁН | DEFEATED |
| bestiary.status.met | ВСТРЕЧАЛСЯ | ENCOUNTERED |
| bestiary.status.recorded | В АРХИВЕ | IN THE ARCHIVE |
| bestiary.status.not_met | НЕ ВСТРЕЧАЛСЯ | NOT ENCOUNTERED |
| bestiary.status.unknown | — | — |
| bestiary.note.met | Запись администратора дополнена после встречи. | The administrator's record has been updated after the encounter. |
| bestiary.note.not_met | Запись ещё не отмечена встречей. Зал подождёт. | The record is not marked by an encounter yet. The hall will wait. |
| bestiary.role.normal | ОБЫЧНЫЙ | COMMON |
| bestiary.role.elite | ЭЛИТНЫЙ | ELITE |
| bestiary.role.miniboss | МИНИ-БОСС | MINI-BOSS |
| bestiary.role.training | УЧЕБНЫЙ | TRAINING |
| bestiary.role.boss | БОСС | BOSS |
| bestiary.role.secret | СКРЫТЫЙ | HIDDEN |
| bestiary.role.final | ФИНАЛ | FINAL |
| bestiary.level.none | ЗАЛ | THE HALL |
| bestiary.level.ice | ЛЕДОВЫЙ ДВОРЕЦ | THE ICE PALACE |
| bestiary.level.corridor | КОРИДОР ВОЗВРАЩЕНИЯ | THE CORRIDOR OF RETURN |
| bestiary.level.cabinet | КАБИНЕТ | THE CABINET |
| bestiary.run.title | ЗАБЕГ · ОТЧЁТ АДМИНИСТРАТОРА | THE RUN · THE ADMINISTRATOR'S REPORT |
| bestiary.run.time | ВРЕМЯ ЗАБЕГА | RUN TIME |
| bestiary.run.location | СЕЙЧАС НА СЦЕНЕ | NOW ON STAGE |
| bestiary.run.act | АКТ | ACT |
| bestiary.run.act1 | I · ПЫЛЬ И НИТИ | I · DUST AND STRINGS |
| bestiary.run.act2 | II · КУКОЛЬНАЯ МАСТЕРСКАЯ | II · THE PUPPET WORKSHOP |
| bestiary.run.act3 | III · ЛЕДОВЫЙ ДВОРЕЦ | III · THE ICE PALACE |
| bestiary.run.act_final | ФИНАЛ · ЗАНАВЕС | THE FINALE · CURTAIN |
| bestiary.run.deaths | ПАДЕНИЙ | FALLS |
| bestiary.run.souls | ДУШ ПРИ СЕБЕ | SOULS IN POCKET |
| bestiary.run.secrets | СЕКРЕТОВ НАЙДЕНО | SECRETS FOUND |
| bestiary.run.bosses | НИТЕЙ ОБРЕЗАНО | STRINGS CUT |
| bestiary.run.bows | ПОКЛОНОВ ЗАЛУ | BOWS TO THE HALL |
| bestiary.run.curtains | ЗАНАВЕСОВ СРЕЗАНО | CURTAINS CUT |
| bestiary.run.levels | МЕСТ ОТКРЫТО | PLACES UNLOCKED |
| bestiary.run.trial | ИСПЫТАНИЕ | THE TRIAL |
| bestiary.run.trial_done | ПРОЙДЕНО | CLEARED |
| bestiary.run.trial_not_done | НЕ ПРОЙДЕНО | NOT CLEARED |
| bestiary.run.archive | АРХИВ ЗАЛА | THE HALL'S ARCHIVE |
| bestiary.run.value_of | {0} / {1} | {0} / {1} |
| bestiary.run.note | Билет № 000009 действителен. Не покидайте зал. | Ticket No. 000009 is valid. Do not leave the hall. |
| bestiary.enemy.usher.name | КЛЮЧНИК-ШВЕЙЦАР | THE KEY USHER |
| bestiary.enemy.usher.lore | Стоит у входа и помнит всех, кто входил. Связка ключей на поясе тяжелее его головы: зал менял замки, а швейцара — нет. | He stands at the entrance and remembers everyone who came in. The ring of keys is heavier than his head: the hall changed locks, but never the usher. |
| bestiary.enemy.usher.tactic | Протокол: поклон, затем двойной звонок. Парируйте второй удар — первый можно пропустить. | The protocol: a bow, then a double bell. Parry the second strike; let the first pass. |
| bestiary.enemy.usher.weak | Спина и выстрел из-под плаща. С поста он не сходит — уводите его от двери. | His back and the shot from under the cloak. He never leaves his post, so draw him away from the door. |
| bestiary.enemy.porter.name | НОСИЛЬЩИК С ТЕЛЕЖКОЙ | THE LUGGAGE PORTER |
| bestiary.enemy.porter.lore | Возит багаж, которого нет. На третьем взмахе чемодан становится тяжелее, чем кажется, и это не метафора. | He carries luggage that is not there. On the third swing the suitcase becomes heavier than it looks, and that is not a metaphor. |
| bestiary.enemy.porter.tactic | Три взмаха, затем бросок багажа. После броска он 1.8 секунды без оружия — это окно. | Three swings, then a luggage throw. After the throw he is weaponless for 1.8 seconds; that is the window. |
| bestiary.enemy.porter.weak | Окно после броска и тяжёлый удар по тележке. В ближнем бою он медленнее, чем кажется. | The window after the throw and a heavy strike at the cart. In close combat he is slower than he looks. |
| bestiary.enemy.mirror.name | ЗЕРКАЛЬНЫЙ ДВОЙНИК | THE MIRROR DOUBLE |
| bestiary.enemy.mirror.lore | Повторяет вашу атаку с задержкой в треть секунды. Чем дольше вы смотрите на него, тем точнее копия. | He repeats your own attack with a third-of-a-second delay. The longer you watch him, the more exact the copy becomes. |
| bestiary.enemy.mirror.tactic | Не задерживайтесь в одном ритме: рвите синхронизацию бездействием, сменой этажа или рывком вверх. | Do not linger in one rhythm: break the sync by standing still, changing floors, or leaping up. |
| bestiary.enemy.mirror.weak | Разрыв синхронизации: вертикальный рывок, подкат, выстрел. Копия всегда отстаёт. | A sync break: vertical dodge, slide, or shot. The copy is always a beat behind. |
| bestiary.enemy.conductor.name | ДИРИЖЁР «МЭТР ТАКТ» | THE CONDUCTOR · MASTER BEAT |
| bestiary.enemy.conductor.lore | Оркестр играет ровно семьдесят два такта в минуту. Дирижёр не отбивает такт — он держит его, как держат дыхание. | The orchestra plays exactly seventy-two beats per minute. The conductor does not beat time; he holds it the way one holds a breath. |
| bestiary.enemy.conductor.tactic | Парируйте точно в бит: сбитый такт сбрасывает всех музыкальных кукол в оглушение. | Parry exactly on the beat: a broken measure staggers every musical puppet. |
| bestiary.enemy.conductor.weak | Сбить такт парированием. После его смерти оркестр теряет ритм до конца боя. | Break the beat with a parry. After his death the orchestra loses the rhythm for the rest of the fight. |
| bestiary.enemy.violinist.name | СКРИПАЧ «ПЕРВАЯ СКРИПКА» | THE VIOLINIST · FIRST CHAIR |
| bestiary.enemy.violinist.lore | Играет на одной струне и стреляет из трёх. Смычок у него длиннее руки, и это не метафора. | He plays on one string and shoots from three. His bow is longer than his arm, and that is not a metaphor. |
| bestiary.enemy.violinist.tactic | Длинный выпад на три с половиной юнита и залп из трёх струн. Парируйте снаряды — они гаснут об пол. | A long lunge of three and a half units and a volley of three strings. Parry the projectiles; they die on the floor. |
| bestiary.enemy.violinist.weak | Парирование рвёт струну. Без залпа он обычный враг с длинным замахом. | A parry snaps the string. Without the volley he is an ordinary enemy with a long windup. |
| bestiary.enemy.chandelier.name | ЛЮСТРА-ОБМАНКА «ПОГАСШАЯ» | THE CHANDELIER TRAP · EXTINGUISHED |
| bestiary.enemy.chandelier.lore | До засады неотличима от декора. Падает сверху в самый неудачный момент, и зал считает это частью номера. | Until the ambush it is indistinguishable from decor. It falls at the worst possible moment, and the hall counts that as part of the act. |
| bestiary.enemy.chandelier.tactic | Три свечи — три слабые точки. Гасите их выстрелами; софит замораживает люстру на месте. | Three candles, three weak points. Shoot them out; a spotlight freezes the chandelier in place. |
| bestiary.enemy.chandelier.weak | Выстрелы по свечам. Огненную лужу после падения можно перепрыгнуть. | Shots at the candles. The burning puddle after the fall can be jumped over. |
| bestiary.enemy.juggler.name | ЖОНГЛЁР «ТРИБЛЬ» | THE JUGGLER · TRIPLE |
| bestiary.enemy.juggler.lore | Три кегли летают быстрее, чем положено по программе. Он держит дистанцию, потому что знает: вблизи номер не читается. | Three pins fly faster than the playbill allows. He keeps his distance because he knows the trick does not read up close. |
| bestiary.enemy.juggler.tactic | Парирование любой кегли станит владельца. После третьего броска он перехватывает дыхание. | Parrying any pin staggers its owner. After the third throw he stops to catch his breath. |
| bestiary.enemy.juggler.weak | Парируйте снаряды и сокращайте дистанцию. Чем ближе вы, тем медленнее его руки. | Parry the projectiles and close the distance. The closer you are, the slower his hands. |
| bestiary.enemy.strongman.name | СИЛАЧ «ШТАНГА» | THE STRONGMAN · BARBELL |
| bestiary.enemy.strongman.lore | Держит штангу, которой нет пары. Разбег у него как выход на манеж: короткий, громкий, с фанфарами пыли. | He holds a barbell that has no pair. His charge is like an entrance: short, loud, with a fanfare of dust. |
| bestiary.enemy.strongman.tactic | Рывок: телеграф, пыль, удар. Не стойте у стены — он сам в неё влетает и стоит оглушённым. | The charge: a telegraph, dust, a hit. Do not stand by the wall; he slams into it himself and stands stunned. |
| bestiary.enemy.strongman.weak | Стена, парирование и выстрел в замахе. Ударная волна от слэма перепрыгивается. | The wall, a parry, and a shot during the windup. The slam shockwave can be jumped over. |
| bestiary.enemy.clown.name | КЛОУН-ХЛОПУШКА «ПИСТОН» | THE CLOWN · PISTON |
| bestiary.enemy.clown.lore | Прыгает, финтит и стреляет конфетти. «Хонк» — не шутка, а окно в спину. | He jumps, feints, and fires confetti. The honk is not a joke; it is a window to his back. |
| bestiary.enemy.clown.tactic | Финт на пятьдесят пятом проценте замаха: не парируйте первый жест, ждите хлопушки. Конус конфетти перепрыгивается. | A feint at fifty-five percent of the windup: do not parry the first gesture, wait for the popper. The confetti cone can be jumped. |
| bestiary.enemy.clown.weak | Спина после промаха и наказание приземления. В воздухе он почти беззащитен. | His back after a miss and a punish on landing. In the air he is nearly defenseless. |
| bestiary.enemy.warden.name | СМОТРИТЕЛЬ АРЕНЫ | THE ARENA WARDEN |
| bestiary.enemy.warden.lore | Башня-щит с руками. Лоб не пробить, но у башни есть спина, а у смотрителя — привычка бить тараном. | A shield-tower with arms. You cannot break the front, but the tower has a back, and the warden has a habit of ramming. |
| bestiary.enemy.warden.tactic | Обход щита: рывок за спину после тарана; парирование отбрасывает его назад. | Go around the shield: dodge behind him after the ram; a parry knocks him back. |
| bestiary.enemy.warden.weak | Выстрел, парирование и спина. После промаха тараном он открыт для комбо. | The shot, the parry, and his back. After a missed ram he is open for a combo. |
| bestiary.enemy.judge.name | СЛЕПОЙ СУДЬЯ | THE BLIND JUDGE |
| bestiary.enemy.judge.lore | Слеп, но слышит всё. «Приговор» — это рывок с молотком, и суд не задаёт вопросов. | Blind, but he hears everything. The Verdict is a lunge with a hammer, and the court asks no questions. |
| bestiary.enemy.judge.tactic | Присядьте или стойте в тишине: без шума цель теряется, и «приговор» бьёт в пустоту. | Crouch or stand in silence: without noise the target is lost, and the Verdict strikes empty air. |
| bestiary.enemy.judge.weak | Тишина: присед, без прыжков и атак. Кольцо вердикта перепрыгивается. | Silence: crouch, no jumps, no attacks. The ring of the verdict can be jumped over. |
| bestiary.enemy.trainee.name | СПОТЫКАЮЩИЙСЯ СЛУЖКА | THE STUMBLING SERVANT |
| bestiary.enemy.trainee.lore | Первый, кого собирают в каждом сезоне. Замах огромный, а шаг — не очень. | The first one assembled every season. A huge windup, but not much of a step. |
| bestiary.enemy.trainee.tactic | Учебный бой: замах почти секунда, удар в землю. Парирование выбивает дубинку. | A training fight: nearly a second of windup and a strike into the ground. A parry knocks the club away. |
| bestiary.enemy.trainee.weak | После парирования дубинка отлетает — служке нечем бить. | After a parry the club flies away; the servant has nothing left to hit with. |
| bestiary.enemy.dummy.name | МАНЕКЕН «СТОЙКА» | THE TRAINING DUMMY |
| bestiary.enemy.dummy.lore | Не бьёт и не умирает. Просто стоит там, где заканчивается репетиция. | It does not strike and does not die. It simply stands where the rehearsal ends. |
| bestiary.enemy.dummy.tactic | Тренажёр: учит окнам комбо, парирования и рывкам без риска. | A trainer: it teaches combo windows, parries, and lunges with no risk. |
| bestiary.enemy.dummy.weak | Слабостей нет. Как и терпения. | No weaknesses. Neither has it any patience. |
| bestiary.boss.black.name | МИСТЕР БЛЭК | MR. BLACK |
| bestiary.boss.director.name | КУКЛОВОД · ИСТИННАЯ ФОРМА | THE PUPPETEER · TRUE FORM |
| bestiary.boss.usher.lore | Швейцар, ставший администратором, администратор, ставший куклой. Он сидит за стойкой регистрации и знает счёт до вас. | An usher who became an administrator, an administrator who became a puppet. He sits at the registration desk and knows the count before yours. |
| bestiary.boss.usher.lore2 | После обрезания нитей он не исчез: зал простил долги и оставил ему кассу. Говорят, он первый, кого выкупили свободой. | When the strings were cut he did not vanish: the hall forgave the debts and left him the box office. They say he was the first one freedom bought back. |
| bestiary.boss.usher.tactic | Первым он не атакует: ждёт вашего замаха и отвечает зеркалом. Атакуйте после его серии и парируйте второй удар. | He does not strike first: he waits for your windup and answers with a mirror. Attack after his combo and parry the second hit. |
| bestiary.boss.usher.weak | Пауза между его поклоном и ударом. Ему честно ударить хочется меньше, чем вам, — этим и пользуйтесь. | The pause between his bow and his strike. He wants to strike honestly less than you do; use that. |
| bestiary.boss.richter.lore | Гигант во фраке, хранящий партитуру, которую сам не слышит. Монокль помнит последний глаз театра. | A giant in a tailcoat, keeper of a score he himself cannot hear. The monocle remembers the theatre's last eye. |
| bestiary.boss.richter.lore2 | Опера начинается с тишины, и он держит её дольше всех. Каждый его удар — такт, который вы обязаны пропустить через себя. | The opera begins with silence, and he holds it longer than anyone. Every blow is a measure you are obliged to let pass through you. |
| bestiary.boss.richter.tactic | Бой идёт в такт. Парируйте на бит — партитура споткнётся; вне такта движения читаются по его смычку. | The fight moves in time. Parry on the beat and the score stumbles; off the beat, read his bow. |
| bestiary.boss.richter.weak | Парирование в такт и удары по равновесию. Его монокль треснул задолго до боя. | On-beat parries and poise damage. His monocle cracked long before the fight. |
| bestiary.boss.bonnie.lore | Клоун, который продаёт зал по местам. Он смеётся первым, чтобы никто не слышал, что смех записан. | The clown who sells the hall seat by seat. He laughs first so no one hears that the laughter is recorded. |
| bestiary.boss.bonnie.lore2 | Нос у него — символ, билет — реликвия. Он выписывает билет в никуда каждому, кто выйдет на манеж. | His nose is a symbol, the ticket is a relic. He writes a ticket to nowhere for everyone who steps into the ring. |
| bestiary.boss.bonnie.tactic | Три удара подряд и прыжки с финтами. Победитель получает билет, и об этом стоит помнить до конца сезона. | Three strikes in a row and jumps with feints. The winner gets the ticket, and that is worth remembering until the season ends. |
| bestiary.boss.bonnie.weak | Парирование снарядов и наказание приземлений. Нос не снимать: он не его. | Parry the projectiles and punish the landings. Do not take the nose off; it is not yours. |
| bestiary.boss.shadow.lore | Она выходит, когда гаснет последний софит. Это не засада, а просьба: доиграть сцену до конца. | She comes out when the last spotlight dies. It is not an ambush but a request: play the scene to its end. |
| bestiary.boss.shadow.lore2 | Свет не вернул её. И не должен был. | The light did not bring her back. And it was not supposed to. |
| bestiary.boss.shadow.tactic | Бой в темноте: ориентируйтесь по вспышкам и звуку. Её собственный замах тоже светится. | A fight in the dark: navigate by flashes and sound. Her own windup glows as well. |
| bestiary.boss.shadow.weak | Дождитесь замаха в свете софита и парируйте. Без света она тоже видит плохо. | Wait for a windup in the spotlight and parry. Without light she sees poorly too. |
| bestiary.boss.puppeteer.lore | Режиссёр без лица: цилиндр, жёлтые глаза и улыбка, которая держится на нитях. | A director without a face: a top hat, yellow eyes, and a smile that is held up by strings. |
| bestiary.boss.puppeteer.lore2 | Он делал кукол из чужих ролей и пришёл за вами в мастерскую. Заказчик не указан — это и есть ответ. | He made puppets out of other people's roles and came for you in the workshop. The client is not named; that is the answer. |
| bestiary.boss.puppeteer.tactic | Бой на нитях: держите дистанцию на развороте, парируйте иглу и наказывайте после срыва нити. | A fight on strings: keep your distance on his turn, parry the needle, punish after the string breaks. |
| bestiary.boss.puppeteer.weak | Срыв нити после парирования — окно на серию. Держитесь ближе к центру, чтобы не ловить удары о стены. | A string break after a parry is a combo window. Stay near the center so you do not eat blows against the walls. |
| bestiary.boss.black.lore | Мистер Блэк приходит, когда гаснет свет. В ледяных кулисах он распоряжается чужим отражением. | Mr. Black comes when the light goes out. In the icy wings he commands someone else's reflection. |
| bestiary.boss.black.lore2 | Он не играет роль — он выдаёт роли. Очки — единственное, что он оставляет после себя. | He does not play a role; he hands out roles. The glasses are the only thing he leaves behind. |
| bestiary.boss.black.tactic | Держите отражения в поле зрения и атакуйте после того, как отражение отстанет от движения. | Keep the reflections in sight and strike after a reflection falls behind the motion. |
| bestiary.boss.black.weak | Отражение движется с задержкой — на этой задержке и строится окно. | The reflection moves with a delay, and the window is built on that delay. |
| bestiary.boss.director.lore | Последняя форма Кукловода — не кукла, а сцена, которая играет себя. Нити больше не нужны: актёры двигаются сами. | The Puppeteer's last form is not a puppet but a stage that plays itself. Strings are no longer needed; the actors move on their own. |
| bestiary.boss.director.lore2 | Чтобы закончить спектакль, не надо побеждать режиссёра. Надо доиграть свою роль и выйти из неё. | To end the performance one need not defeat the director. One must play one's role to the end and step out of it. |
| bestiary.boss.director.tactic | Финал: три фазы, смена света и пола. Парируйте в такт и не давайте зажать себя у занавеса. | The finale: three phases, shifting light and floor. Parry on the beat and do not let it pin you against the curtain. |
| bestiary.boss.director.weak | Каждая фаза начинается с паузы — это подарок залу и вам. Найдите ритм и режьте нити. | Each phase begins with a pause: a gift to the hall and to you. Find the rhythm and cut the strings. |

## Достижения «Аплодисменты зала» (раунд 3, вкладка «Награды»)

Хранятся в `PlayerPrefs` (`potb.ach.v1.<id>`), не в сейве; ключи — `ach.<id>.title/.desc`.
Тост в правом верхнем углу берёт `ach.toast.header` + те же title/desc.

| key | RU | EN |
| --- | --- | --- |
| bestiary.tab.rewards | НАГРАДЫ | REWARDS |
| bestiary.rewards.title | АПЛОДИСМЕНТЫ ЗАЛА | THE HALL APPLAUDS |
| bestiary.rewards.progress | ЗАСЧИТАНО: {0} / {1} | AWARDED: {0} / {1} |
| bestiary.rewards.hint | Награды выдаёт зал за находки и победы. W/S — листать список. | The hall awards these for finds and victories. W/S — browse the list. |
| ach.toast.header | АПЛОДИСМЕНТЫ · {0} / {1} | APPLAUSE · {0} / {1} |
| ach.first_fall.title | ПЕРВЫЙ ЗАНАВЕС | FIRST CURTAIN |
| ach.first_fall.desc | Упасть впервые — это тоже выход на сцену. Счёт открыт. | Falling for the first time is an entrance too. The count is open. |
| ach.fallen_25.title | ДВАДЦАТЬ ПЯТЬ НА БИС | TWENTY-FIVE ENCORES |
| ach.fallen_25.desc | Двадцать пять падений. Зал уже знает ваш счёт, если не имя. | Twenty-five falls. The hall already knows your count, if not your name. |
| ach.first_bow.title | ПЕРВЫЙ ПОКЛОН | FIRST BOW |
| ach.first_bow.desc | Поклонитесь пустому залу. Он всё равно ответит. | Bow to the empty hall. It will answer anyway. |
| ach.first_secret.title | ЗА ЗАНАВЕСОМ | BEHIND THE CURTAIN |
| ach.first_secret.desc | Найдите первый секрет театра: записку, ложу или клетку. | Find the theatre's first secret: a note, a box, or a cage. |
| ach.all_secrets.title | ЗАЛ БЕЗ СЕКРЕТОВ | NO SECRETS LEFT |
| ach.all_secrets.desc | Ложа №13, ложа для глухих, клетка без номера и Тень — все четыре найдены. | Box No. 13, the box for the deaf, the cage without a number and the Shadow — all four found. |
| ach.usher_down.title | АДМИНИСТРАТОР | THE ADMINISTRATOR |
| ach.usher_down.desc | Обрежьте нити Кристиана. После этого он хотя бы честен. | Cut Christian's strings. At least afterwards he is honest. |
| ach.richter_down.title | ХРАНИТЕЛЬ ПАРТИТУРЫ | KEEPER OF THE SCORE |
| ach.richter_down.desc | Победите Рихтера и заберите последний глаз театра. | Defeat Richter and take the theatre's last eye. |
| ach.bonnie_down.title | БИЛЕТ В НИКУДА | A TICKET TO NOWHERE |
| ach.bonnie_down.desc | Победите Бонни. Билет действителен только в одну сторону. | Defeat Bonnie. The ticket is valid one way only. |
| ach.trial_cleared.title | ИСПЫТАНИЕ ЗАСЧИТАНО | THE TRIAL COUNTS |
| ach.trial_cleared.desc | Пройдите комнату испытаний. Зал аплодирует, даже если это не вам. | Clear the trial room. The hall applauds, even if not for you. |
| ach.book_read.title | ЗАПИСИ АДМИНИСТРАТОРА | THE ADMINISTRATOR'S NOTES |
| ach.book_read.desc | Прочитайте «Книгу зала». Теперь вы знаете счёт. | Read the Hall's Book. Now you know the count. |
| ach.twist_seen.title | ПЕРВАЯ КУКЛА | THE FIRST PUPPET |
| ach.twist_seen.desc | Услышьте признание Кристиана. Нити помнят вашу маску. | Hear Christian's confession. The strings remember your mask. |
| ach.act2_started.title | КУКОЛЬНАЯ МАСТЕРСКАЯ | THE PUPPET WORKSHOP |
| ach.act2_started.desc | Войдите в мастерскую. Антракт окончен. | Enter the workshop. The intermission is over. |
| ach.puppeteer_down.title | НИТИ ОБРЕЗАНЫ | STRINGS CUT |
| ach.puppeteer_down.desc | Победите Кукловода в мастерской. Заказчик не указан. | Defeat the Puppeteer in the workshop. The client is not named. |
| ach.black_down.title | МИСТЕР БЛЭК | MR. BLACK |
| ach.black_down.desc | Победите Мистера Блэка в Ледовом дворце и заберите очки. | Defeat Mr. Black in the Ice Palace and take the glasses. |
| ach.finale_seen.title | ЗАНАВЕС | CURTAIN |
| ach.finale_seen.desc | Дойдите до финала — любого. Зал опускает занавес и для вас. | Reach the finale — any of them. The hall lowers the curtain for you too. |
