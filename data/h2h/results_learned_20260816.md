# Head-to-head 2026-08-16T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 18 fires, scored 11; excluded: {'08-16 map20260816-63962': 'no truth at T+12h', '08-16 map20260816-66244': 'no truth at T+12h', '08-16 map20260816-69592': 'no truth at T+12h', '08-16 map20260816-69872': 'no our run', '08-16 map20260816-69899': 'no truth at T+12h', '08-16 map20260816-70286': 'no our run', '08-16 map20260816-71558': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.402 | 0.273 |
| learned | 0.431 | 0.307 |
| buffer | 0.267 | 0.169 |
| pyre10 | 0.305 | 0.171 |
| pyre30 | 0.424 | 0.190 |
| pyre50 | 0.373 | 0.189 |
| pyre70 | 0.381 | 0.193 |
| pyre90 | 0.374 | 0.180 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.693 | 0.203 | 0.186 | 3.42 | 3.02 | 0.541 | 0.143 |
| learned | 0.685 | 0.200 | 0.183 | 3.42 | 3.02 | 0.578 | 0.165 |
| pyre10 | 0.172 | 0.431 | 0.140 | 0.40 | 0.62 | 0.113 | 0.082 |
| pyre30 | 0.371 | 0.498 | 0.270 | 0.74 | 0.89 | 0.174 | 0.110 |
| pyre50 | 0.444 | 0.377 | 0.256 | 1.18 | 1.48 | 0.200 | 0.114 |
| pyre70 | 0.510 | 0.349 | 0.261 | 1.46 | 1.35 | 0.249 | 0.117 |
| pyre90 | 0.539 | 0.260 | 0.213 | 2.07 | 1.67 | 0.308 | 0.111 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.029 [-0.047, +0.169], macro +0.084 [+0.006, +0.165], P(ours better, pooled) 0.763
- ours_minus_buffer: pooled +0.135 [+0.022, +0.195], macro +0.104 [+0.007, +0.196], P(ours better, pooled) 0.987
- learned_minus_pyre50: pooled +0.058 [-0.045, +0.333], macro +0.118 [-0.003, +0.249], P(ours better, pooled) 0.782
- learned_minus_buffer: pooled +0.164 [+0.040, +0.354], macro +0.138 [-0.025, +0.294], P(ours better, pooled) 0.989
- learned_minus_ours: pooled +0.029 [-0.023, +0.165], macro +0.034 [-0.040, +0.109], P(ours better, pooled) 0.785
- pyre50_minus_buffer: pooled +0.106 [-0.002, +0.146], macro +0.020 [-0.065, +0.098], P(ours better, pooled) 0.971

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260816-61398 | wa-luna | 0.25 | 111 | 0.14 | 0.10 | 0.31 | 0.33/8.31 | 0.12/1.87 |
| map20260816-63369 | wa-little-giant | 0.25 | 599 | 0.33 | 0.25 | 0.04 | 0.76/2.52 | 0.25/0.66 |
| map20260816-63588 | or-paradise | 3.28 | 304 | 0.18 | 0.17 | 0.17 | 0.52/3.02 | 0.23/1.33 |
| map20260816-63715 | or-hagen | 1.6 | 361 | 0.31 | 0.17 | 0.12 | 0.47/1.57 | 0.23/1.58 |
| map20260816-64659 | wa-border-1 | 14.15 | 1602 | 0.36 | 0.07 | 0.12 | 0.61/2.21 | 0.07/0.55 |
| map20260816-65080 | id-cascade-three-links | 1.9 | 18 | 0.33 | 0.00 | 0.00 | 0.89/28.94 | 0.00/12.56 |
| map20260816-65489 | or-grasshopper | 1.58 | 1205 | 0.06 | 0.20 | 0.17 | 0.48/11.76 | 0.10/0.39 |
| map20260816-67083 | id-moose-mountain | 1.6 | 81 | 0.19 | 0.00 | 0.25 | 0.38/14.62 | 0.01/1.96 |
| map20260816-68718 | nm-frijoles | 3.55 | 6998 | 0.51 | 0.51 | 0.35 | 0.90/2.79 | 0.68/1.48 |
| map20260816-69004 | or-wrights-spring | 1.58 | 533 | 0.19 | 0.13 | 0.00 | 0.44/4.01 | 0.17/1.63 |
| map20260816-70044 | or-austin | 1.57 | 1470 | 0.40 | 0.47 | 0.33 | 0.17/0.29 | 0.35/0.72 |
