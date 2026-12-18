# Head-to-head 2026-08-18T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 20 fires, scored 15; excluded: {'08-18 map20260818-66204': 'no our run', '08-18 map20260818-66433': 'no our run', '08-18 map20260818-67572': 'no our run', '08-18 map20260818-67765': 'no our run', '08-18 map20260818-68722': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.322 | 0.310 |
| learned | 0.472 | 0.300 |
| buffer | 0.264 | 0.209 |
| pyre10 | 0.263 | 0.238 |
| pyre30 | 0.267 | 0.237 |
| pyre50 | 0.272 | 0.233 |
| pyre70 | 0.266 | 0.201 |
| pyre90 | 0.247 | 0.196 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.330 | 0.167 | 0.125 | 1.97 | 4.03 | 0.479 | 0.129 |
| learned | 0.393 | 0.199 | 0.152 | 1.97 | 4.03 | 0.526 | 0.141 |
| pyre10 | 0.089 | 0.282 | 0.072 | 0.31 | 0.50 | 0.155 | 0.100 |
| pyre30 | 0.139 | 0.242 | 0.097 | 0.57 | 1.29 | 0.226 | 0.121 |
| pyre50 | 0.174 | 0.167 | 0.093 | 1.04 | 1.75 | 0.277 | 0.096 |
| pyre70 | 0.209 | 0.135 | 0.089 | 1.55 | 2.61 | 0.289 | 0.085 |
| pyre90 | 0.243 | 0.110 | 0.082 | 2.21 | 3.43 | 0.331 | 0.077 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.050 [+0.001, +0.121], macro +0.077 [+0.002, +0.167], P(ours better, pooled) 0.977
- ours_minus_buffer: pooled +0.058 [+0.020, +0.131], macro +0.101 [+0.002, +0.202], P(ours better, pooled) 0.996
- learned_minus_pyre50: pooled +0.200 [+0.063, +0.241], macro +0.067 [-0.013, +0.146], P(ours better, pooled) 0.998
- learned_minus_buffer: pooled +0.208 [+0.073, +0.249], macro +0.091 [-0.005, +0.180], P(ours better, pooled) 0.998
- learned_minus_ours: pooled +0.150 [-0.003, +0.196], macro -0.009 [-0.106, +0.084], P(ours better, pooled) 0.973
- pyre50_minus_buffer: pooled +0.008 [-0.018, +0.052], macro +0.024 [-0.052, +0.098], P(ours better, pooled) 0.757

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260818-61398 | wa-luna | 14.48 | 387 | 0.18 | 0.19 | 0.38 | 0.04/0.73 | 0.20/1.90 |
| map20260818-63368 | wa-three-queens | 0.58 | 98 | 0.30 | 0.29 | 0.00 | 0.66/6.13 | 0.29/0.91 |
| map20260818-63369 | wa-little-giant | 0.58 | 430 | 0.24 | 0.23 | 0.15 | 0.50/7.95 | 0.23/1.01 |
| map20260818-63588 | or-paradise | 0.87 | 2746 | 0.44 | 0.29 | 0.27 | 0.48/1.19 | 0.10/0.20 |
| map20260818-63715 | or-hagen | 0.87 | 1000 | 0.31 | 0.08 | 0.10 | 0.76/4.03 | 0.14/1.75 |
| map20260818-64659 | wa-border-1 | 1.47 | 12056 | 0.28 | 0.24 | 0.24 | 0.14/0.17 | 0.01/0.02 |
| map20260818-65080 | id-cascade-three-links | 14.8 | 229 | 0.00 | 0.00 | 0.30 | 0.00/7.54 | 0.00/2.45 |
| map20260818-65489 | or-grasshopper | 0.53 | 272 | 0.59 | 0.02 | 0.07 | 0.92/2.30 | 0.04/4.84 |
| map20260818-65718 | wa-high-lava | 0.53 | 9 | 0.33 | 0.11 | 0.00 | 0.78/27.89 | 0.33/4.56 |
| map20260818-67083 | id-moose-mountain | 14.8 | 1639 | 0.24 | 0.35 | 0.24 | 0.07/0.09 | 0.35/1.02 |
| map20260818-68718 | nm-frijoles | 3.87 | 2042 | 0.44 | 0.46 | 0.47 | 0.83/8.36 | 0.92/6.05 |
| map20260818-69004 | or-wrights-spring | 0.83 | 469 | 0.11 | 0.17 | 0.00 | 0.23/2.75 | 0.43/2.50 |
| map20260818-69592 | ca-mp18 | 1.43 | 508 | 0.27 | 0.38 | 0.13 | 0.33/9.66 | 0.84/6.27 |
| map20260818-69899 | ca-timber | 0.83 | 959 | 0.38 | 0.32 | 0.41 | 0.85/6.70 | 0.10/0.54 |
| map20260818-70044 | or-austin | 2.53 | 1426 | 0.53 | 0.39 | 0.38 | 0.60/1.26 | 0.17/0.42 |
