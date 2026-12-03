# LDtk maps validation

Status: **PASS**

- **tutorial**: 108x20, hazards=3, reachable cells=172
  entities: `{"player_spawn": 1, "checkpoint": 2, "enemy": 2, "curtain": 1, "spotlight": 2, "poster": 2, "tutorial_zone": 9, "door": 1, "decor": 16}`
- **foyer**: 140x20, hazards=3, reachable cells=198
  entities: `{"player_spawn": 1, "poster": 7, "checkpoint": 4, "spotlight": 5, "enemy": 6, "curtain": 1, "playbill": 1, "boss": 1, "trial_gate": 1, "door": 3, "bow_spot": 1, "decor": 25}`
- **opera**: 160x22, hazards=3, reachable cells=264
  entities: `{"player_spawn": 1, "poster": 4, "checkpoint": 3, "spotlight": 4, "enemy": 6, "playbill": 1, "curtain": 4, "boss": 1, "door": 1, "decor": 22}`
- **circus**: 150x20, hazards=14, reachable cells=243
  entities: `{"player_spawn": 1, "poster": 3, "spotlight": 4, "enemy": 5, "checkpoint": 3, "playbill": 1, "curtain": 3, "trap": 2, "boss": 1, "door": 1, "decor": 23}`
- **trial**: 64x18, hazards=4, reachable cells=106
  entities: `{"player_spawn": 1, "checkpoint": 2, "poster": 1, "spotlight": 2, "trial_arena": 1, "enemy": 6, "door": 1, "decor": 10}`
- **workshop**: 150x22, hazards=14, reachable cells=244
  entities: `{"player_spawn": 1, "checkpoint": 3, "enemy": 11, "boss": 1, "playbill": 1, "poster": 3, "spotlight": 4, "curtain": 2, "door": 1, "decor": 38}`

## Silhouette similarity vs old ASCII maps

- tutorial: 0.7865
- foyer: 0.8433
- opera: 0.8328
- circus: 0.8533
- trial: 0.8730

## ASCII fallback legend

OK: все символы ASCII-экспорта входят в легенду текущего `LevelBuilder` (включая `D` — дверь, ложное предупреждение снято).

- **tutorial**: 108x20, декор=Coprwz
- **foyer**: 140x20, декор=CNToprwz
- **opera**: 160x22, декор=Coprwz
- **circus**: 150x20, декор=Coprwz
- **trial**: 64x18, декор=Coprz
- **workshop**: 150x22, декор=CToprwz

## Errors

_none_

## Warnings

_none_

## Act II workshop

Focused report: `reports/workshop_validation.md`.

- workshop vs tutorial: 0.7963
- workshop vs foyer: 0.8054
- workshop vs opera: 0.7360
- workshop vs circus: 0.8097
- workshop vs trial: 0.7687
- workshop vs old ASCII circus: 0.7883
- workshop vs old ASCII foyer: 0.8186
- workshop vs old ASCII opera: 0.7633
- workshop vs old ASCII trial: 0.7500
- workshop vs old ASCII tutorial: 0.7199
