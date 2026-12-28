# Observed weather and 12 h growth, leave one year out (development; 6904 fire-days, 818 fires, 707 days)

Lower is better. Primary: trees, + weather minus history, days resampled.

| model | features | log-RMSE | minus history (days resampled) | minus history (fires resampled) |
|---|---|---|---|---|
| trees | history | 1.344 |  | |
| trees | + weather | 1.321 | -0.023 [-0.033, -0.014] | -0.023 [-0.033, -0.013] |
| trees | + shuffled weather (control) | 1.343 | -0.001 [-0.008, +0.005] | -0.001 [-0.008, +0.005] |
| ridge | history | 1.369 |  | |
| ridge | + weather | 1.355 | -0.014 [-0.023, -0.006] | -0.014 [-0.020, -0.008] |
| ridge | + shuffled weather (control) | 1.372 | +0.003 [+0.001, +0.006] | +0.003 [+0.001, +0.005] |

## By held-out year and growth size (trees)

| rows | n | history | + weather | difference (days resampled) |
|---|---|---|---|---|
| 2018 | 1575 | 1.326 | 1.284 | -0.042 [-0.058, -0.025] |
| 2019 | 520 | 1.429 | 1.412 | -0.017 [-0.044, +0.008] |
| 2020 | 1641 | 1.345 | 1.315 | -0.030 [-0.053, -0.009] |
| 2021 | 2202 | 1.348 | 1.341 | -0.008 [-0.026, +0.010] |
| 2026 | 966 | 1.312 | 1.292 | -0.020 [-0.048, +0.005] |
| biggest 10% growth | 691 | 1.638 | 1.594 | -0.044 [-0.079, -0.010] |
| the rest | 6213 | 1.307 | 1.287 | -0.020 [-0.030, -0.010] |

Rank correlation of what history misses (observed minus predicted) with each weather input: vs +0.05, vpd +0.09, erc +0.05, fm100 -0.04, pr -0.06, hdw +0.11, d_vs +0.09, d_vpd +0.08, d_hdw +0.12, turn -0.01.
