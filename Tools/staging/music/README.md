# Музыка «Puppeteers of the Abyss» — процедурный саундтрек акта I

Здесь лежит полностью синтезированный (numpy, без сэмплов) саундтрек: 8 тем локаций/боссов
+ секретная тема Тени + короткий победный стингер. Всё написано генератором в этом каталоге,
файлы можно перегенерировать одной командой.

## Файлы

| Файл | Что это | Формат |
|---|---|---|
| `theme_tutorial.wav` | обучение: шкатулка/целеста, пыль | 44.1 kHz, stereo, 16 bit PCM, loop |
| `theme_foyer.wav` | Фойе-хаб: тёплый вальс 3/4 с контрабасом и камином | то же |
| `theme_opera.wav` | Оперный театр: струнные, орган, скрипичная ария | то же |
| `theme_circus.wav` | Цирк: расстроенный каллиоп, туба, ксилофон | то же |
| `theme_trial.wav` | Комната испытаний: минимализм, тиканье, гул | то же |
| `boss_usher.wav` | босс `boss.usher`: вальс-угроза, ключи/колокольчик | то же |
| `boss_richter.wav` | босс `boss.richter`: быстрые струнные остинато, скрипка, орган | то же |
| `boss_bonnie.wav` | босс `boss.bonnie`: хаотичный цирковой босс-темп | то же |
| `theme_shadow.wav` | секрет `boss.shadow`: почти без звука, обертоны/шёпот | то же |
| `stinger_victory.wav` | победа над боссом, 6.8 с | то же, **не loop** |
| `manifest.json` | манифест для `MusicManager` (id, path, duration, BPM, key, mood, playAt, loop, gainDb) | JSON |
| `render_report.json` | замеры рендера: пики/RMS/полосы/гейны стемов | JSON |
| `verification_report.json` | результат `verify_music.py` | JSON |
| `synth.py` | DSP-движок: осцилляторы, инструменты, реверб, мастер | Python/numpy |
| `compose.py` | партитуры всех 10 треков + рендер + манифест | Python/numpy |
| `verify_music.py` | проверка уровней/петель/длительностей/манифеста | Python/numpy |

## Как перегенерировать

```powershell
cd "E:\PUPPETEERS OF THE ABYSS\Tools\staging\music"
& "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" compose.py
& "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" verify_music.py
```

Рендер всех 10 треков — ~2 минуты на CPU, numpy 2.3, PIL/ffmpeg не нужны.

## Почему петли стыкуются сэмпл-в-сэмпл

Каждый зацикленный трек рендерится в **круговой буфер длиной ровно в петлю**. Частоты всех
длительных осцилляторов привязываются к гармонической сетке петли (`f = k·SR/L`), поэтому фаза
на сэмпле `L` совпадает с фазой на сэмпле `0`; хвосты нот и шумовых слоёв заворачиваются в начало,
а реверберация считается **циклической свёрткой** (FFT длиной L). Итог — обычный WAV, который
можно включать с `AudioSource.loop = true` без кроссфейда, затухания на стыке и щелчка.

## Замеры (пик/громкость)

- пик каждого файла: **-3.0 dBFS** (по 16-битной шкале), клиппинга нет;
- RMS: примерно −18…−26 dBFS в зависимости от плотности аранжировки (у тихих/секретных тем ниже);
- петлевой шов в `verification_report.json`: `loopSeamRatio` < 1.6 (отношение скачка на стыке
  к 99.5-му процентилю обычных межсэмпловых скачков) — фактически «шва нет»;
- `gainDb` в манифесте — рекомендованная подстройка громкости в `MusicManager`, чтобы темы
  воспринимались ровно (боссы громче локаций, секрет — почти беззвучен).

## Формат и OGG

ffmpeg в этой системе не найден, поэтому отдаётся WAV PCM 16 bit (импортируется Unity «из коробки»).
Если появится ffmpeg — можно сконвертировать без потери петли:

```powershell
ffmpeg -i theme_foyer.wav -c:a libvorbis -q:a 6 theme_foyer.ogg
```

Для бесшовных петель в Unity лучше оставить PCM (Load Type: Decompress On Load / Streaming,
Compression Format: PCM), чтобы Vorbis-padding не сдвинул начало петли.

## Куда это встраивается в игру

В `GameAudio` уже есть каркас музыкального слоя (добавлен смежным пассом, в этом каталоге
файлы не трогались): две `AudioSource` (`musicA`/`musicB`), `ThemeForLevel()`, `ThemeForBoss()`,
`PlayTheme(themeId, fade)` с кроссфейдом и загрузкой `Resources.Load<AudioClip>("Audio/Music/" + id)`.
Темы уже вызываются из `LevelBuilder.Build()` и `BossPuppet.EnterAggro()`.

Что осталось сделать интегратору (файлы игры не менялись этим пассом):

1. скопировать 10 WAV в `Assets/Game/Resources/Audio/Music/` — имена совпадают с id из
   `manifest.json` (`theme_tutorial.wav`, `boss_usher.wav`, ...);
2. импорт-настройки: `Load Type = Decompress On Load` (или Streaming), `Compression Format = PCM`,
   `Preload Audio Data = off`, `Force To Mono = off` — иначе Vorbis-padding может сдвинуть петлю;
3. завести каталог треков (из `manifest.json`): `gainDb` (применять как трим `MusicVolume`),
   `priority` (200 stinger > 120 secret > 100 boss > 10 level), `crossfadeSec`;
4. добавить `PlayStinger("stinger_victory", ...)` (loop=false, отдельный `AudioSource`) на
   `CutsceneDirector.PlayVictory`; после стингера — возврат к теме локации;
5. добавить `DuckMusic(dB, attack, release)` (кат-сцены —6 дБ, пауза —3 дБ, стингер —9 дБ) и
   приглушение процедурного эмбиента (`SetAmbience(0.06–0.08)`), когда играет музыка;
6. для ГДД-слоя «низкое здоровье» — снапшот `AudioMixer` с low-pass + сердцебиение (`Sfx`).

Полный план с полями/методами — в отчёте пасса (ответ музыканта), в JSON-манифесте поле
`integrationNotes` дублирует ключевые договорённости.


Все треки — оригинальная работа, сгенерированная этим кодом; сторонних сэмплов нет.
