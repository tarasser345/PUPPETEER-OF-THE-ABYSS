# LDtk maps validation

Status: **PASS**

- **tutorial**: 108x20, hazards=3, reachable cells=172
  entities: `{"player_spawn": 1, "checkpoint": 2, "enemy": 2, "curtain": 1, "spotlight": 2, "poster": 2, "tutorial_zone": 9, "door": 1}`
- **foyer**: 140x20, hazards=3, reachable cells=198
  entities: `{"player_spawn": 1, "poster": 7, "checkpoint": 4, "spotlight": 5, "enemy": 6, "curtain": 1, "playbill": 1, "boss": 1, "trial_gate": 1, "door": 3, "bow_spot": 1}`
- **opera**: 160x22, hazards=3, reachable cells=264
  entities: `{"player_spawn": 1, "poster": 4, "checkpoint": 3, "spotlight": 4, "enemy": 6, "playbill": 1, "curtain": 4, "boss": 1, "door": 1}`
- **circus**: 150x20, hazards=14, reachable cells=243
  entities: `{"player_spawn": 1, "poster": 3, "spotlight": 4, "enemy": 5, "checkpoint": 3, "playbill": 1, "curtain": 3, "trap": 2, "boss": 1, "door": 1}`
- **trial**: 64x18, hazards=4, reachable cells=106
  entities: `{"player_spawn": 1, "checkpoint": 2, "poster": 1, "spotlight": 2, "trial_arena": 1, "enemy": 6, "door": 1}`

## Silhouette similarity vs old ASCII maps

- tutorial: 0.7865
- foyer: 0.8433
- opera: 0.8328
- circus: 0.8533
- trial: 0.8730

## Errors

_none_

## Warnings

- [ascii:tutorial] chars not in current LevelBuilder legend: ['D']
- [ascii:foyer] chars not in current LevelBuilder legend: ['D']
- [ascii:opera] chars not in current LevelBuilder legend: ['D']
- [ascii:circus] chars not in current LevelBuilder legend: ['D']
- [ascii:trial] chars not in current LevelBuilder legend: ['D']
