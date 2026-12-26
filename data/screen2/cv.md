# Extra cell features and score smoothing, Aug 2-30, out of fold by fire (development; n = 714 fire-days)

Groups: hot = hot3_d, hot6_d, hot24_d, hot48_d, frp_s, frp_l, log_nhot12, log_frp12, hot_trend; grow = grow2_d, log_rate2, accel, adv12_km, dist_over_adv, dist_over_even, log_perim_km; wind = wind_cos, wind_align, ws_mean, ws_max, m1_mean, m100; terrain = dz_m, grade, burn_frac; heat2 = frp_xs, frp24_s, frp48_s, bins48; seg = seg_frp_s, seg_frp_l, seg_hot_d, seg_frp24_s, seg_bins48

| variant | IoU at observed area | IoU at persistence area | diff vs base, observed area (better/worse) | diff vs base, persistence area |
|---|---|---|---|---|
| base | 0.221 | 0.174 | | |
| +hot | 0.237 | 0.181 | +0.016 [+0.012, +0.020] 391/254 | +0.007 [+0.005, +0.010] 362/227 |
| +grow | 0.228 | 0.178 | +0.008 [+0.004, +0.012] 363/276 | +0.005 [+0.002, +0.007] 342/254 |
| +wind | 0.221 | 0.173 | +0.001 [-0.003, +0.004] 329/306 | -0.001 [-0.003, +0.002] 308/292 |
| +terrain | 0.220 | 0.174 | -0.001 [-0.003, +0.001] 299/331 | -0.000 [-0.001, +0.001] 288/285 |
| +heat2 | 0.232 | 0.177 | +0.011 [+0.007, +0.016] 372/269 | +0.003 [+0.001, +0.005] 340/256 |
| +seg | 0.232 | 0.179 | +0.011 [+0.007, +0.015] 366/281 | +0.006 [+0.003, +0.008] 344/252 |
| +hot+grow | 0.240 | 0.182 | +0.020 [+0.015, +0.025] 403/246 | +0.008 [+0.005, +0.011] 363/248 |
| +all | 0.236 | 0.181 | +0.016 [+0.010, +0.021] 391/256 | +0.008 [+0.005, +0.011] 370/235 |
| base, smoothed sigma 75 m | 0.222 | 0.175 | +0.002 [-0.000, +0.004] 382/246 | +0.001 [-0.000, +0.002] 344/230 |
| base, smoothed sigma 188 m | 0.219 | 0.173 | -0.001 [-0.005, +0.003] 324/316 | -0.000 [-0.002, +0.002] 319/282 |
| base, smoothed sigma 375 m | 0.216 | 0.171 | -0.004 [-0.010, +0.002] 294/346 | -0.003 [-0.006, +0.001] 279/330 |
| +all, smoothed sigma 75 m | 0.236 | 0.181 | +0.015 [+0.010, +0.021] 358/283 | +0.008 [+0.004, +0.011] 346/254 |
| +all, smoothed sigma 188 m | 0.231 | 0.180 | +0.011 [+0.004, +0.017] 332/311 | +0.006 [+0.002, +0.010] 334/273 |
| +all, smoothed sigma 375 m | 0.225 | 0.175 | +0.005 [-0.003, +0.013] 309/339 | +0.001 [-0.004, +0.006] 286/331 |

## Gain importance, all features, fit on all fire-days

dist_over_adv 0.215, frp_s 0.069, dist_over_even 0.056, frp_xs 0.045, m100 0.042, m1_mean 0.033, grow_dist_km 0.032, ws_max 0.031, log_frp12 0.029, hot_trend 0.029, seg_frp_l 0.028, dist_km 0.027, log_size 0.027, ws_mean 0.027, log_nhot12 0.026, grow_cos 0.021, log_rate 0.019, log_rate2 0.018, seg_hot_d 0.017, adv12_km 0.017, wind_align 0.016, frp_l 0.016, log_perim_km 0.015, accel 0.015, seg_frp_s 0.014, hot24_d 0.014, hot48_d 0.011, wind_cos 0.010, hot_dist_km 0.010, seg_frp24_s 0.009, frac_reach 0.009, dist_rel 0.008, hot3_d 0.007, fbfm40 0.007, grow2_d 0.005, frp48_s 0.003, grade 0.003, slope 0.003, dz_m 0.003, hot6_d 0.003, toa_min_h 0.003, seg_bins48 0.002, cc 0.002, frp24_s 0.002, burn_frac 0.002, toa_adj1_h 0.002, bins48 0.000
