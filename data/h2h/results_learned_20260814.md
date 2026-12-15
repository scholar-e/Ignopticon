# Head-to-head 2026-08-14T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 28 fires, scored 13; excluded: {'08-14 map20260814-61855': 'no our run', '08-14 map20260814-63368': 'no truth at T+12h', '08-14 map20260814-65080': 'no our run', '08-14 map20260814-65718': 'no truth at T+12h', '08-14 map20260814-66204': 'no our run', '08-14 map20260814-66244': 'no our run', '08-14 map20260814-66510': 'no truth at T+12h', '08-14 map20260814-67572': 'no our run', '08-14 map20260814-67765': 'no our run', '08-14 map20260814-68722': 'no our run', '08-14 map20260814-69872': 'no our run', '08-14 map20260814-69899': 'no our run', '08-14 map20260814-70065': 'no our run', '08-14 map20260814-70286': 'no our run', '08-14 map20260814-71107': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.382 | 0.238 |
| learned | 0.465 | 0.296 |
| buffer | 0.253 | 0.133 |
| pyre10 | 0.289 | 0.143 |
| pyre30 | 0.308 | 0.158 |
| pyre50 | 0.282 | 0.147 |
| pyre70 | 0.213 | 0.113 |
| pyre90 | 0.235 | 0.124 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.573 | 0.070 | 0.067 | 8.18 | 3.38 | 0.594 | 0.122 |
| learned | 0.711 | 0.087 | 0.084 | 8.18 | 3.38 | 0.690 | 0.155 |
| pyre10 | 0.145 | 0.168 | 0.085 | 0.86 | 1.16 | 0.117 | 0.067 |
| pyre30 | 0.193 | 0.176 | 0.101 | 1.09 | 1.36 | 0.166 | 0.086 |
| pyre50 | 0.207 | 0.137 | 0.090 | 1.52 | 1.76 | 0.171 | 0.086 |
| pyre70 | 0.251 | 0.115 | 0.085 | 2.19 | 2.34 | 0.180 | 0.073 |
| pyre90 | 0.356 | 0.105 | 0.088 | 3.40 | 3.82 | 0.259 | 0.082 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.101 [+0.008, +0.250], macro +0.092 [+0.033, +0.164], P(ours better, pooled) 0.989
- ours_minus_buffer: pooled +0.129 [+0.010, +0.284], macro +0.105 [+0.020, +0.194], P(ours better, pooled) 0.988
- learned_minus_pyre50: pooled +0.184 [+0.087, +0.338], macro +0.149 [+0.072, +0.240], P(ours better, pooled) 1.000
- learned_minus_buffer: pooled +0.212 [+0.087, +0.374], macro +0.162 [+0.056, +0.269], P(ours better, pooled) 1.000
- learned_minus_ours: pooled +0.083 [+0.040, +0.114], macro +0.057 [+0.015, +0.101], P(ours better, pooled) 0.999
- pyre50_minus_buffer: pooled +0.028 [-0.026, +0.089], macro +0.013 [-0.037, +0.069], P(ours better, pooled) 0.849

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260814-61398 | wa-luna | 1.9 | 480 | 0.28 | 0.25 | 0.21 | 0.48/2.32 | 0.16/0.31 |
| map20260814-63369 | wa-little-giant | 1.9 | 601 | 0.38 | 0.12 | 0.10 | 0.52/1.83 | 0.06/0.23 |
| map20260814-63374 | or-0722-rosenbaum | 0.97 | 140 | 0.05 | 0.00 | 0.00 | 1.00/258.74 | 0.00/4.01 |
| map20260814-63588 | or-paradise | 1.85 | 432 | 0.44 | 0.40 | 0.15 | 0.44/0.80 | 0.65/1.76 |
| map20260814-63715 | or-hagen | 4.95 | 1487 | 0.29 | 0.22 | 0.08 | 0.26/0.74 | 0.17/0.49 |
| map20260814-63962 | wa-ptarmigan | 0.98 | 46 | 0.11 | 0.00 | 0.00 | 0.89/47.43 | 0.15/2.96 |
| map20260814-64659 | wa-border-1 | 1.9 | 1302 | 0.60 | 0.17 | 0.14 | 0.85/3.22 | 0.10/0.25 |
| map20260814-65489 | or-grasshopper | 1.88 | 399 | 0.06 | 0.01 | 0.02 | 0.24/3.38 | 0.02/3.81 |
| map20260814-66433 | wa-sinlahekin | 1.9 | 47 | 0.00 | 0.00 | 0.00 | 0.98/58.57 | 0.00/1.81 |
| map20260814-68718 | nm-frijoles | 2.6 | 324 | 0.17 | 0.01 | 0.07 | 1.00/33.38 | 0.36/18.21 |
| map20260814-69004 | or-wrights-spring | 1.85 | 108 | 0.00 | 0.04 | 0.17 | 0.00/6.71 | 0.04/5.88 |
| map20260814-69592 | ca-mp18 | 0.95 | 2698 | 0.51 | 0.54 | 0.54 | 0.73/3.42 | 0.27/0.48 |
| map20260814-70044 | or-austin | 0.97 | 859 | 0.21 | 0.14 | 0.26 | 0.32/2.16 | 0.25/1.55 |
