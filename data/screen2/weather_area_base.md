# Forecast weather for growth area, Aug 2-30 (development; n = 714; held out by day and fire; cell order "base")

timing = ws_max, ws_top3, ws_mean, ws_late, wind_shift, vpd_max, rh_min, dry_hours, hdw_max, d_ws, d_vpd, d_hdw; upper = gust_max, gust_factor, rain_mm, hpbl_max, cape_max, c_haines, vent_max. Area = sqrt(persistence x learned) (entry 48). CIs resample days; better/worse in fire-days.

| area model | log error of the learned part | mean IoU | pooled IoU | vs now, ridge |
|---|---|---|---|---|
| now, ridge | 1.484 | 0.180 | 0.185 | +0.000 [+0.000, +0.000] 0/0 |
| now, trees | 1.604 | 0.177 | 0.184 | -0.003 [-0.006, -0.000] 313/356 |
| +timing, ridge | 1.535 | 0.180 | 0.186 | +0.000 [-0.002, +0.002] 354/311 |
| +timing, trees | 1.568 | 0.180 | 0.185 | +0.000 [-0.002, +0.003] 352/320 |
| +upper air, gust, rain, ridge | 1.526 | 0.179 | 0.184 | -0.001 [-0.003, +0.001] 328/331 |
| +upper air, gust, rain, trees | 1.602 | 0.178 | 0.181 | -0.002 [-0.005, +0.001] 324/351 |
| +both, ridge | 1.561 | 0.179 | 0.186 | -0.001 [-0.003, +0.002] 323/345 |
| +both, trees | 1.596 | 0.180 | 0.183 | +0.000 [-0.002, +0.004] 349/324 |
| perfect area |  | 0.221 | 0.243 | +0.041 [+0.036, +0.045] 439/236 |

## Worst case: capture at the same total area

Each rule is scaled so its total marked area equals 10x the observed growth; capture is then comparable.

| rule | pooled capture | biggest 10% of fire-days | fire-days >= 80% captured |
|---|---|---|---|
| current (multiple of the area) | 0.851 | 0.826 | 0.779 |
| 90% quantile trees, now | 0.834 | 0.791 | 0.864 |
| 90% quantile trees, +timing | 0.835 | 0.782 | 0.898 |
| 90% quantile trees, +upper air, gust, rain | 0.837 | 0.788 | 0.877 |
| 90% quantile trees, +both | 0.831 | 0.772 | 0.901 |
