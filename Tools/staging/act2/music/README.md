# Музыка Акта II — «Кукольная мастерская»

Три процедурных трека для второй части демо. Синтез — тот же движок, что и в Акте I
(`Tools/staging/music/synth.py`): numpy, вейвтейбл-осцилляторы, шум, круговая свёртка-реверб,
рендер в круговой буфер длиной ровно в петлю. Файлы 44.1 kHz stereo 16-bit PCM WAV, пик −3.0 dBFS,
петли сэмпл-в-сэмпл (`AudioSource.loop = true` без кроссфейда).

## Файлы

| Файл | Что это |
|---|---|
| `theme_workshop.wav` | локация `workshop`: стук молотков по наковальне, скрип шестерён, старая шкатулка, низкий гул. 72 BPM 4/4, D minor, 66.67 с |
| `boss_puppeteer.wav` | босс `boss.puppeteer` (Кукловод): струнные остинато, орган, высокие пиццикато-«нити». 140 BPM 4/4, D minor, 61.71 с |
| `theme_act2_finale.wav` | финал Акта II / титры демо: виолончель, орган, хор, шкатулка. 60 BPM 4/4, D minor/Eb, 40.00 с |
| `manifest.json` | id / path / bpm / meter / bars / key / mood / playAt / priority / loop / gainDb / seam / format |
| `render_report.json` | метрики рендера (пики, полосы, громкости стемов, время) |
| `verification_report.json` | результат `verify_act2.py` (формат, пик, петля, длительность, пульс, хрома) |
| `act2_music_preview.md` | превью-отчёт: таблица, разбор каждого трека, метод петли, замеры |
| `preview_contact_sheet.png` | волновая форма + спектрограмма каждого трека, разметка секций |
| `compose_act2.py` | партитуры трёх треков + рендер + манифест |
| `verify_act2.py` | замеры/проверки (пик −3 ±0.25 dBFS, `loopSeamRatio` ≤ 1.6, длительность, BPM, тональность) |
| `preview_act2.py` | контактный лист и превью-отчёт |

## Перегенерировать

```powershell
cd "E:\PUPPETEERS OF THE ABYSS\Tools\staging\act2\music"
$py = "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py compose_act2.py      # ~30 c: 3 WAV + manifest.json + render_report.json
& $py verify_act2.py       # verification_report.json, exit 0 = PASS
& $py preview_act2.py      # act2_music_preview.md + preview_contact_sheet.png
```

`compose_act2.py` **импортирует** движок из `Tools/staging/music/synth.py` (не копирует и не правит
его); в каталог движка ничего не пишется (`sys.dont_write_bytecode`).

## Замеры (последний рендер)

| id | peak | RMS | A-weighted | loopSeamRatio | пульс |
|---|---|---|---|---|---|
| `theme_workshop` | −3.00 | −25.62 | −29.69 | 0.428 | 72 BPM, ratio 1.00 |
| `boss_puppeteer` | −3.00 | −21.89 | −26.13 | 0.040 | 140 BPM, ratio 0.95 |
| `theme_act2_finale` | −3.00 | −18.67 | −22.77 | 0.025 | 60 BPM, справочно |

Порог `loopSeamRatio` — 1.6 (как в Акте I): скачок на стыке / 99.5-й процентиль обычных
межсэмпловых скачков. 0.428 — самый «шумный» стык (шестерни/молотки), но в пределах нормы и
не слышен как щелчок.

## Куда это встраивается

- `GameAudio.ThemeForLevel("workshop")` → `theme_workshop`;
  `GameAudio.ThemeForBoss("boss.puppeteer")` → `boss_puppeteer`;
  `theme_act2_finale` — явным `PlayTheme("theme_act2_finale", 2.5f)` на карточке `end2`/титрах.
- WAV копируются в `Assets/Game/Resources/Audio/Music/` (имена = id из манифеста).
  `Assets/Game/Editor/MusicImportSettings.cs` уже ставит PCM / Decompress On Load / Preload off.
- `gainDb` — рантайм-трим через громкость музыки (см. `integrationNotes` в `manifest.json`).
- Тексты Акта II (включая титры и тизер) — `Tools/staging/act2/texts/act2_texts.md`.

Все треки — оригинальная процедурная работа, сторонних сэмплов нет.
