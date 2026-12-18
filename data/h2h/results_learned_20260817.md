# Head-to-head 2026-08-17T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 17 fires, scored 8; excluded: {'08-17 map20260817-61398': 'no truth at T+12h', '08-17 map20260817-63962': 'no our run', '08-17 map20260817-64659': 'no truth at T+12h', '08-17 map20260817-65718': 'no burnable growth', '08-17 map20260817-66204': 'no our run', '08-17 map20260817-66433': 'no truth at T+12h', '08-17 map20260817-67083': 'no burnable growth', '08-17 map20260817-69592': 'no our run', '08-17 map20260817-69899': 'no burnable growth'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.440 | 0.297 |
| learned | 0.439 | 0.327 |
| buffer | 0.313 | 0.187 |
| pyre10 | 0.319 | 0.200 |
| pyre30 | 0.275 | 0.191 |
| pyre50 | 0.315 | 0.215 |
| pyre70 | 0.313 | 0.208 |
| pyre90 | 0.317 | 0.216 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.752 | 0.188 | 0.177 | 4.00 | 3.62 | 0.559 | 0.180 |
| learned | 0.791 | 0.197 | 0.188 | 4.00 | 3.62 | 0.579 | 0.179 |
| pyre10 | 0.135 | 0.254 | 0.097 | 0.53 | 1.06 | 0.165 | 0.106 |
| pyre30 | 0.221 | 0.225 | 0.126 | 0.98 | 1.35 | 0.215 | 0.120 |
| pyre50 | 0.204 | 0.209 | 0.115 | 0.97 | 1.44 | 0.273 | 0.122 |
| pyre70 | 0.227 | 0.209 | 0.122 | 1.09 | 1.65 | 0.264 | 0.120 |
| pyre90 | 0.434 | 0.223 | 0.173 | 1.95 | 2.26 | 0.361 | 0.126 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.125 [+0.029, +0.197], macro +0.082 [-0.011, +0.183], P(ours better, pooled) 0.992
- ours_minus_buffer: pooled +0.127 [+0.048, +0.259], macro +0.111 [-0.001, +0.233], P(ours better, pooled) 0.999
- learned_minus_pyre50: pooled +0.124 [+0.083, +0.236], macro +0.112 [+0.027, +0.214], P(ours better, pooled) 1.000
- learned_minus_buffer: pooled +0.126 [+0.079, +0.279], macro +0.140 [+0.022, +0.256], P(ours better, pooled) 1.000
- learned_minus_ours: pooled -0.001 [-0.029, +0.102], macro +0.030 [-0.014, +0.081], P(ours better, pooled) 0.500
- pyre50_minus_buffer: pooled +0.002 [-0.058, +0.141], macro +0.028 [-0.081, +0.148], P(ours better, pooled) 0.506

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260817-63369 | wa-little-giant | 14.12 | 226 | 0.18 | 0.28 | 0.01 | 0.68/11.73 | 0.63/4.29 |
| map20260817-63588 | or-paradise | 0.58 | 492 | 0.22 | 0.01 | 0.18 | 0.65/3.74 | 0.02/1.43 |
| map20260817-63715 | or-hagen | 1.18 | 526 | 0.57 | 0.41 | 0.13 | 0.58/1.00 | 0.39/0.63 |
| map20260817-65080 | id-cascade-three-links | 1.9 | 220 | 0.20 | 0.27 | 0.16 | 0.53/3.50 | 0.51/2.87 |
| map20260817-65489 | or-grasshopper | 1.15 | 508 | 0.38 | 0.06 | 0.15 | 0.38/0.64 | 0.05/0.84 |
| map20260817-68718 | nm-frijoles | 2.8 | 4439 | 0.51 | 0.37 | 0.39 | 0.87/4.27 | 0.16/0.38 |
| map20260817-69004 | or-wrights-spring | 1.15 | 76 | 0.00 | 0.00 | 0.16 | 0.17/19.47 | 0.00/16.59 |
| map20260817-70044 | or-austin | 0.53 | 636 | 0.31 | 0.33 | 0.31 | 0.61/3.08 | 0.42/1.45 |
