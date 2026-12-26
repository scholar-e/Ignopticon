# Forecast weather for growth area, Aug 2-30 (development; n = 714; held out by day and fire; cell order "pall")

timing = ws_max, ws_top3, ws_mean, ws_late, wind_shift, vpd_max, rh_min, dry_hours, hdw_max, d_ws, d_vpd, d_hdw; upper = gust_max, gust_factor, rain_mm, hpbl_max, cape_max, c_haines, vent_max. Area = sqrt(persistence x learned) (entry 48). CIs resample days; better/worse in fire-days.

| area model | log error of the learned part | mean IoU | pooled IoU | vs now, ridge |
|---|---|---|---|---|
| now, ridge | 1.453 | 0.191 | 0.207 | +0.000 [+0.000, +0.000] 0/0 |
| now, trees | 1.580 | 0.188 | 0.201 | -0.003 [-0.006, -0.000] 294/384 |
| +timing, ridge | 1.501 | 0.191 | 0.208 | +0.000 [-0.002, +0.002] 332/337 |
| +timing, trees | 1.564 | 0.190 | 0.202 | -0.001 [-0.004, +0.002] 334/342 |
| +upper air, gust, rain, ridge | 1.497 | 0.190 | 0.206 | -0.000 [-0.002, +0.001] 341/331 |
| +upper air, gust, rain, trees | 1.574 | 0.188 | 0.200 | -0.003 [-0.006, +0.001] 313/365 |
| +both, ridge | 1.532 | 0.190 | 0.208 | -0.001 [-0.003, +0.002] 326/349 |
| +both, trees | 1.574 | 0.190 | 0.200 | -0.001 [-0.004, +0.002] 333/345 |
| perfect area |  | 0.236 | 0.264 | +0.045 [+0.039, +0.052] 460/222 |

## Worst case: capture at the same total area

Each rule is scaled so its total marked area equals 10x the observed growth; capture is then comparable.

| rule | pooled capture | biggest 10% of fire-days | fire-days >= 80% captured |
|---|---|---|---|
| current (multiple of the area) | 0.860 | 0.844 | 0.784 |
| 90% quantile trees, now | 0.841 | 0.797 | 0.859 |
| 90% quantile trees, +timing | 0.832 | 0.777 | 0.892 |
| 90% quantile trees, +upper air, gust, rain | 0.845 | 0.799 | 0.885 |
| 90% quantile trees, +both | 0.835 | 0.781 | 0.901 |
