# Heads pass — 12 голов для Puppeteers of the Abyss

Staging-пакет художника голов: полные головы вместо «белых кругов» у боссов и врагов.
В `Assets/` и код намеренно ничего не менялось. Всё содержимое — в
`Tools/staging/heads/`.

## Состав

| Файл | Кому |
|---|---|
| `head_usher.png` | Швейцар-ключник (Фойе), `EnemyKind.Usher` |
| `head_porter.png` | Носильщик с тележкой (Фойе), `EnemyKind.Porter` / `Executioner` |
| `head_conductor.png` | Дирижёр «Мэтр Такт» (Опера), `EnemyKind.Conductor` |
| `head_violinist.png` | Скрипач «Первая скрипка» (Опера), `EnemyKind.Violinist` |
| `head_chandelier.png` | Люстра-обманка «Погасшая» (Опера) |
| `head_juggler.png` | Жонглёр «Трибль» (Цирк), `EnemyKind.Juggler` |
| `head_clown.png` | Клоун-хлопушка «Пистон» (Цирк), `EnemyKind.Clown` |
| `head_warden.png` | Смотритель арены (Испытание), `EnemyKind.Warden` / `Guard` |
| `head_judge.png` | Слепой судья (Испытание), `EnemyKind.Judge` |
| `head_trainee.png` | Спотыкающийся служка (Обучение), `EnemyKind.Trainee` |
| `head_boss.png` | Кристиан, Администратор (`boss.usher`, default boss head) |
| `head_player_final.png` | Бездушный — финальная маска с золотым швом |

`manifest.json` — id, файл, кому, палитра (имена + hex), описание, `headScaleRecommendation`,
контракт движка и результаты PIL-валидации по каждому файлу.
`INTEGRATION.md` — схема `Resources/Art/heads/` + `headSprite`, точный фикс
`PuppetRig.ResolvePart` (он и есть причина «белых кругов»), таблица `headScale`, риски.

## Контракт

- 160×160 RGBA, PPU 256, пивот `P.Head = (0.5, 0.0)` — как у `player/head*.png`.
- Низ головы — тёмная шея-столбик, доходящая до кромки; нижняя строка непрозрачна по центру
  x=80 (ширина 34–48 px после контура). Голова перекрывает верх торса на 18.56 px, поэтому
  стык с воротником не даёт шва.
- Прозрачный фон, непрозрачная доля 0.43–0.63, палитра `Palette.cs` + смеси, тёмный контур
  2 px, лёгкое зерно/потёртость, без крови и фотореализма.
- Головы детерминированы: `src/gen_heads.py` (seed на голову), painter PIL/numpy SS=4.

## Превью

- `preview/contact_sheet.png` — все 12 в ряд с подписями.
- `preview/contact_sheet_ingame.png` — силуэт/читаемость на 160, 96, 64, 40 px.
- `preview/torso_join_lineup.png` — голова на своём костюмном торсе с рекомендуемым `headScale`.
- `preview/neck_closeup.png` — 2.2× зум на стык шеи и воротника.

## Перегенерация и проверка

```
C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe ^
  Tools\staging\heads\src\gen_heads.py            # все головы
  Tools\staging\heads\src\gen_heads.py usher boss # выборочно
  ...\python.exe Tools\staging\heads\src\build_manifest.py   # PIL-валидация + manifest.json
  ...\python.exe Tools\staging\heads\src\make_preview.py     # превью
```

Скрипты пишут только в `Tools/staging/heads/`. Ассеты в `Assets/` не читаются на запись;
торсы для превью берутся из `Assets/Game/Resources/Art/costumes/<id>/torso.png` (read-only).
