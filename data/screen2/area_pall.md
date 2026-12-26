# Growth area, Aug 2-30, out of fold by fire (development; n = 714); cell order = OOF scores "pall"

ridge47 = entry 47 features; + adds log_nhot12, log_frp12, hot_trend, log_rate2, accel, log_perim_km, ws_mean, ws_max, m1_mean, m100, log_hot24_1km, share_hot24_1km. geo = sqrt(persistence x learned), entry 48. Diff vs geo ridge47 (the current rule), paired bootstrap.

| area | mean IoU | pooled IoU | area ratio pooled | log-RMSE | diff vs geo ridge47 (better/worse) |
|---|---|---|---|---|---|
| persist | 0.181 | 0.196 | 2.23 | 1.872 | -0.011 [-0.015, -0.007] 272/411 |
| oracle | 0.236 | 0.264 | 1.00 | 0.000 | +0.044 [+0.038, +0.051] 461/220 |
| ridge47 | 0.177 | 0.170 | 0.56 | 1.430 | -0.016 [-0.020, -0.011] 267/414 |
| geo ridge47 | 0.192 | 0.208 | 1.06 | 1.528 | +0.000 [+0.000, +0.000] 0/0 |
| ridge+ | 0.176 | 0.171 | 0.58 | 1.447 | -0.016 [-0.021, -0.012] 278/405 |
| geo ridge+ | 0.193 | 0.208 | 1.06 | 1.532 | +0.000 [-0.001, +0.001] 340/324 |
| gbm47 | 0.170 | 0.163 | 0.57 | 1.575 | -0.023 [-0.028, -0.017] 278/409 |
| geo gbm47 | 0.191 | 0.205 | 1.04 | 1.551 | -0.002 [-0.004, +0.000] 316/360 |
| gbm+ | 0.171 | 0.162 | 0.58 | 1.553 | -0.021 [-0.027, -0.015] 283/401 |
| geo gbm+ | 0.191 | 0.203 | 1.04 | 1.539 | -0.001 [-0.003, +0.001] 327/351 |

## Worst-case size from a learned upper quantile (pooled capture, area / observed growth, share of fire-days >= 80% captured)

| rule | pooled capture | area / observed | fire-days >= 80% |
|---|---|---|---|
| 8.838 x geo ridge47 (entry 50 rule, area model OOF here) | 0.848 | 9.3 | 0.765 |
| GBM quantile 0.9 on + features | 0.417 | 1.6 | 0.412 |
| GBM quantile 0.95 on + features | 0.464 | 1.9 | 0.499 |
| GBM quantile 0.975 on + features | 0.501 | 2.3 | 0.573 |
