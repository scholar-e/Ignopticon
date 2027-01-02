# Will it grow in 12 h? Frozen model (2018-2021) on 2026, tested once

Intervals resample fires.

## Stop: fires with fresh heat at the issue

1482 fire-days, 215 fires, 72.2% grew

| score | AUC | minus recent rate | quiet days flagged when 90% of growing ones are |
|---|---|---|---|
| recent rate | 0.714 [+0.672, +0.749] |  | 0.633 |
| history + heat (frozen) | 0.814 [+0.784, +0.841] | +0.100 [+0.073, +0.130] | 0.512 |

| forecast chance | fire-days | mean forecast | grew |
|---|---|---|---|
| (0.0, 0.1] | 17 | 0.08 | 0.06 |
| (0.1, 0.25] | 52 | 0.17 | 0.10 |
| (0.25, 0.5] | 142 | 0.38 | 0.30 |
| (0.5, 0.75] | 345 | 0.64 | 0.61 |
| (0.75, 0.9] | 399 | 0.83 | 0.79 |
| (0.9, 1.0] | 527 | 0.96 | 0.94 |

## Wake-up: no fresh heat, heat within 5 days

2170 fire-days, 283 fires, 15.3% grew

| score | AUC | minus recent rate | quiet days flagged when 90% of growing ones are |
|---|---|---|---|
| recent rate | 0.762 [+0.737, +0.791] |  | 1.000 |
| history + heat (frozen) | 0.791 [+0.759, +0.819] | +0.029 [+0.001, +0.054] | 0.572 |

| forecast chance | fire-days | mean forecast | grew |
|---|---|---|---|
| (0.0, 0.1] | 1129 | 0.04 | 0.04 |
| (0.1, 0.25] | 493 | 0.17 | 0.17 |
| (0.25, 0.5] | 402 | 0.35 | 0.30 |
| (0.5, 0.75] | 128 | 0.59 | 0.53 |
| (0.75, 0.9] | 17 | 0.80 | 0.59 |
| (0.9, 1.0] | 1 | 0.92 | 1.00 |
