# False alarms on quiet 2018-2021 fire-days (entry 65): 320 sampled, 116 with a forecast, 101 fires

Frozen models, scored once. Weighted to all quiet fire-days; intervals resample fires.

| outcome | grew at the issue overpass | did not |
|---|---|---|
| done | 64 | 52 |
| no heat | 14 | 188 |
| todo | 2 | 0 |

Share of quiet fire-days that get a forecast at all: 0.259 [0.206, 0.314].

## Quiet fire-days with a forecast

| forecast growth of at least | ours | ELMFIRE | ours minus ELMFIRE |
|---|---|---|---|
| 0.5 km2 | 0.282 [0.200, 0.380] | 0.861 [0.775, 0.938] | -0.579 [-0.685, -0.461] |
| 1 km2 (primary) | 0.221 [0.149, 0.309] | 0.770 [0.663, 0.873] | -0.549 [-0.661, -0.434] |
| 5 km2 | 0.031 [0.013, 0.054] | 0.354 [0.247, 0.464] | -0.323 [-0.435, -0.214] |

| false area, km2 | mean | median |
|---|---|---|
| ours | 0.95 [0.64, 1.35] | 0.03 |
| ELMFIRE | 13.60 [6.72, 22.46] | 2.75 |
| our tight worst case | 8.36 [5.67, 11.92] | 0.22 |

## Telling growing (139, entry 64) from quiet (116) fire-days by forecast area (0.5 = chance)

| forecast | AUC |
|---|---|
| ours | 0.824 [0.766, 0.875] |
| ELMFIRE | 0.658 [0.572, 0.741] |
| recent growth rate x 12 h | 0.824 [0.765, 0.874] |
| ours minus ELMFIRE | 0.166 [0.083, 0.257] |
| ours minus recent rate | 0.000 [-0.013, 0.012] |

## Alarm = forecast growth of at least 1 km2, natural mix of fire-days with a forecast

| forecast | growing days alarmed | quiet days alarmed | alarms on fires that grew |
|---|---|---|---|
| ours | 0.703 [0.618, 0.779] | 0.221 [0.144, 0.309] | 0.826 [0.758, 0.883] |
| elmfire | 0.915 [0.865, 0.958] | 0.770 [0.658, 0.869] | 0.639 [0.557, 0.714] |

Without any forecast rule, 0.599 of fire-days with a forecast grew.

| year | with forecast | ours >= 1 km2 | ELMFIRE >= 1 km2 |
|---|---|---|---|
| 2018 | 23 | 0.220 | 0.673 |
| 2019 | 23 | 0.214 | 0.893 |
| 2020 | 31 | 0.189 | 0.781 |
| 2021 | 39 | 0.245 | 0.761 |

Caveats: growth is FEDS growth: cloud, smoke or a missed overpass can hide real growth; the models were trained on growing fire-days only; same input limits as entry 63.
