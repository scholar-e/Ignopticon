# Anatomy of the learned cell order, Aug 2-30, out of fold by fire (development; n = 714 fire-days)

- Observed growth inside the domain: pooled 0.939, mean per fire-day 0.984; fire-days with under half inside: 0.008.
- Mean IoU at the observed area: physics order 0.181, learned 0.221; if every in-domain growth cell ranked first 0.976.

## Growth by dist_km (in-domain cells; each fire-day weight 1; top-N at the observed area)

| bin | share of observed growth | caught | precision of marked |
|---|---|---|---|
| 0-0.1 | 0.442 | 0.439 | 0.328 |
| 0.1-0.2 | 0.191 | 0.407 | 0.372 |
| 0.2-0.4 | 0.162 | 0.268 | 0.356 |
| 0.4-0.8 | 0.106 | 0.171 | 0.329 |
| 0.8-1.6 | 0.056 | 0.100 | 0.290 |
| >1.6 | 0.026 | 0.012 | 0.208 |

## Growth by hot_dist_km (in-domain cells; each fire-day weight 1; top-N at the observed area)

| bin | share of observed growth | caught | precision of marked |
|---|---|---|---|
| 0-0.2 | 0.070 | 0.641 | 0.377 |
| 0.2-0.5 | 0.308 | 0.526 | 0.366 |
| 0.5-1 | 0.282 | 0.338 | 0.321 |
| 1-2 | 0.156 | 0.191 | 0.309 |
| 2-5 | 0.091 | 0.046 | 0.192 |
| >5 | 0.072 | 0.015 | 0.057 |
| missing | 0.004 | 0.477 | 0.477 |

## Growth by grow_dist_km (in-domain cells; each fire-day weight 1; top-N at the observed area)

| bin | share of observed growth | caught | precision of marked |
|---|---|---|---|
| 0-0.1 | 0.225 | 0.676 | 0.347 |
| 0.1-0.2 | 0.162 | 0.460 | 0.372 |
| 0.2-0.5 | 0.216 | 0.270 | 0.351 |
| 0.5-1 | 0.130 | 0.156 | 0.318 |
| 1-2 | 0.085 | 0.088 | 0.277 |
| >2 | 0.092 | 0.063 | 0.217 |
| missing | 0.073 | 0.287 | 0.269 |

## Location skill by observed growth km2

| bin | fire-days | physics order | learned | in-domain share |
|---|---|---|---|---|
| 0-0.1 | 73 | 0.056 | 0.055 | 0.998 |
| 0.1-0.5 | 145 | 0.144 | 0.174 | 0.998 |
| 0.5-2 | 207 | 0.192 | 0.240 | 0.996 |
| 2-10 | 195 | 0.244 | 0.286 | 0.974 |
| 10-1e+09 | 94 | 0.178 | 0.242 | 0.942 |

## Location skill by fire size km2

| bin | fire-days | physics order | learned | in-domain share |
|---|---|---|---|---|
| 0-10 | 157 | 0.209 | 0.250 | 0.966 |
| 10-100 | 322 | 0.193 | 0.230 | 0.984 |
| 100-1e+09 | 235 | 0.145 | 0.187 | 0.995 |

## Learning curve and model settings (same folds; diff vs base, paired bootstrap by fire-day)

| variant | IoU at observed area | IoU at persistence area | diff vs base, observed area (better/worse) | diff vs base, persistence area |
|---|---|---|---|---|
| base (300 rounds, 31 leaves) | 0.221 | 0.174 | | |
| 25% of training fires | 0.212 | 0.168 | -0.008 [-0.012, -0.004] 262/382 | -0.006 [-0.008, -0.003] 250/362 |
| 50% of training fires | 0.216 | 0.171 | -0.005 [-0.009, -0.000] 278/361 | -0.003 [-0.005, -0.001] 276/318 |
| 1000 rounds | 0.216 | 0.171 | -0.004 [-0.007, -0.002] 268/353 | -0.002 [-0.004, -0.001] 258/322 |
| 100 rounds | 0.223 | 0.175 | +0.003 [+0.001, +0.005] 322/292 | +0.001 [+0.000, +0.002] 292/265 |

Stopped here to free the machine; 127 / 15 leaves, min leaf 1000 and lr 0.02 were not run.
