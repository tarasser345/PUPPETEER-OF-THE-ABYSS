# Костюмы PuppetRig — staging

Полные наборы тела куклы для `PuppetRig` (PUPPETEERS OF THE ABYSS): 4 босса, 10 врагов
по локациям и базовый герой. Собрано агентом-костюмером как **staging**: в `Assets/` и код
игры ничего не менялось — перенос и диф движка описаны в [INTEGRATION.md](INTEGRATION.md).

## Что здесь лежит

```
<id>/                     15 папок-наборов (id = costumeId)
  torso.png               160×208  pivot 0.50,0.00
  arm_upper.png            64×128  pivot 0.50,1.00
  arm_lower.png            56×112  pivot 0.50,1.00
  leg_upper.png            72×144  pivot 0.50,1.00
  leg_lower.png            64×128  pivot 0.50,1.00
  foot.png                 72×40   pivot 0.35,0.70
  scarf.png (опц.)        320×112  pivot 0.06,0.55   только player, shadow
preview/<id>_preview.png   сборка куклы по позициям PuppetRig на нейтральном фоне
preview/contact_sheet.png  все 15 костюмов в приоритетном порядке
preview/contact_sheet_parts.png  те же наборы по частям
manifest.json              метаданные: палитры, файлы, силуэты, costumeId
validation.md              автопроверка каждого PNG
gen_costumes.py            драйвер: генерация, превью, манифест, валидация
costume_lib.py             движок: перекраска палитрой, варп силуэта, оверлеи, финишинг
costume_defs.py            описания 15 костюмов
INTEGRATION.md             как подключить к движку (пути, costumeId, тинт, проверки)
```

## Приоритет (как заказывалось)

1. `boss_usher`, `boss_richter`, `boss_bonnie`, `shadow`
2. `foyer_usher`, `foyer_porter`, `foyer_guard`, `foyer_mirror`
3. `opera_conductor`, `opera_violinist`, `opera_chandelier`
4. `circus_juggler`, `circus_strongman`, `circus_clown`
5. `player` — базовая кукла с очень лёгкой полировкой канта; силуэт не менялся.

## Как это сделано

* **Перекраска сохраняет оригинальную живопись**: каждый пиксель базовой части раскладывается
  на смесь 12 цветов палитры `Palette.cs` и пересобирается из палитры костюма — сохраняются
  трещины, стежки, потёртости и градиенты.
* **Силуэт**: построчный горизонтальный варп (широкие плечи / тонкая талия / расклёшенные
  рукава), альфа-маски и «рваные» края, плюс нарисованные поверх детали — фалды, эполеты,
  воротники, фартуки, пластины, кольца, свечи, осколки, рюши, горох/полосы/клетка/леопард.
* **Финишинг как у базового арта**: чернильный контур, тёплый rim-light, зерно/пятна,
  потёртости. Все оверлеи рисуются в 4× суперсэмплинге.

## Генерация

```powershell
$py = "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Tools\staging\costumes\gen_costumes.py              # все 15 наборов
& $py Tools\staging\costumes\gen_costumes.py boss_usher   # точечно
```

Детерминировано (фиксированные seed'ы), зависимостей кроме PIL/numpy нет.

## Валидация

`validation.md` (генерируется автоматически) проверяет для каждого PNG:

* формат RGBA, точный размер холста, прозрачные углы (фон);
* доля непрозрачных пикселей 10–80 %;
* наличие «суставного» пикселя под пивотом (низ торса, верх конечностей, зона ступни);
* носок ступни направлен вправо (как в базовом арте);
* отличие силуэта от базовой части (1 − IoU) — по наборам до 0.45.

Все 15 наборов проходят проверки (`all checks passed: yes` в `validation.md`).
