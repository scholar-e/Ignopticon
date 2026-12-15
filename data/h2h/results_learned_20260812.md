# Head-to-head 2026-08-12T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 21 fires, scored 12; excluded: {'08-12 map20260812-61855': 'no truth at T+12h', '08-12 map20260812-63960': 'no truth at T+12h', '08-12 map20260812-65682': 'no truth at T+12h', '08-12 map20260812-66204': 'no burnable growth', '08-12 map20260812-66433': 'no truth at T+12h', '08-12 map20260812-67614': 'no truth at T+12h', '08-12 map20260812-67885': 'no truth at T+12h', '08-12 map20260812-68082': 'no our run', '08-12 map20260812-69506': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.349 | 0.345 |
| learned | 0.347 | 0.364 |
| buffer | 0.307 | 0.250 |
| pyre10 | 0.311 | 0.268 |
| pyre30 | 0.302 | 0.257 |
| pyre50 | 0.313 | 0.243 |
| pyre70 | 0.276 | 0.239 |
| pyre90 | 0.257 | 0.238 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.551 | 0.210 | 0.180 | 2.62 | 3.15 | 0.547 | 0.162 |
| learned | 0.547 | 0.209 | 0.178 | 2.62 | 3.15 | 0.620 | 0.178 |
| pyre10 | 0.111 | 0.211 | 0.078 | 0.53 | 0.45 | 0.124 | 0.089 |
| pyre30 | 0.171 | 0.205 | 0.103 | 0.84 | 0.59 | 0.182 | 0.118 |
| pyre50 | 0.245 | 0.208 | 0.127 | 1.18 | 0.90 | 0.236 | 0.133 |
| pyre70 | 0.357 | 0.185 | 0.139 | 1.93 | 1.39 | 0.313 | 0.151 |
| pyre90 | 0.495 | 0.123 | 0.109 | 4.03 | 3.06 | 0.439 | 0.131 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.036 [-0.061, +0.168], macro +0.102 [+0.013, +0.180], P(ours better, pooled) 0.778
- ours_minus_buffer: pooled +0.041 [-0.019, +0.149], macro +0.094 [+0.027, +0.163], P(ours better, pooled) 0.879
- learned_minus_pyre50: pooled +0.034 [-0.081, +0.189], macro +0.122 [+0.005, +0.224], P(ours better, pooled) 0.750
- learned_minus_buffer: pooled +0.039 [-0.032, +0.165], macro +0.114 [+0.035, +0.184], P(ours better, pooled) 0.850
- learned_minus_ours: pooled -0.002 [-0.061, +0.079], macro +0.020 [-0.048, +0.101], P(ours better, pooled) 0.456
- pyre50_minus_buffer: pooled +0.006 [-0.055, +0.085], macro -0.007 [-0.054, +0.042], P(ours better, pooled) 0.562

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260812-61398 | wa-luna | 1.28 | 273 | 0.64 | 0.33 | 0.33 | 0.89/4.92 | 0.33/0.91 |
| map20260812-63588 | or-paradise | 0.67 | 841 | 0.27 | 0.20 | 0.27 | 0.43/3.88 | 0.12/0.65 |
| map20260812-63715 | or-hagen | 0.68 | 3893 | 0.41 | 0.27 | 0.19 | 0.52/1.41 | 0.14/0.27 |
| map20260812-65080 | id-cascade-three-links | 1.28 | 1790 | 0.17 | 0.09 | 0.23 | 0.54/4.62 | 0.09/1.03 |
| map20260812-65395 | or-big-grass | 14.58 | 134 | 0.00 | 0.00 | 0.00 | 0.00/4.72 | 0.02/68.19 |
| map20260812-65489 | or-grasshopper | 0.67 | 3588 | 0.19 | 0.26 | 0.14 | 0.40/2.01 | 0.41/1.70 |
| map20260812-65718 | wa-high-lava | 0.67 | 258 | 0.39 | 0.19 | 0.19 | 0.39/0.99 | 0.05/0.09 |
| map20260812-67083 | id-moose-mountain | 0.68 | 468 | 0.49 | 0.26 | 0.29 | 0.90/7.74 | 0.50/2.39 |
| map20260812-67572 | mt-bobcat-lakes | 1.28 | 648 | 0.27 | 0.06 | 0.13 | 0.61/10.41 | 0.19/5.66 |
| map20260812-67765 | mt-sand-creek | 1.28 | 12593 | 0.31 | 0.31 | 0.34 | 0.52/2.40 | 0.16/0.61 |
| map20260812-69592 | ca-mp18 | 0.63 | 3807 | 0.65 | 0.37 | 0.48 | 0.79/2.43 | 0.31/0.88 |
| map20260812-70640 | co-post | 2.0 | 3666 | 0.34 | 0.57 | 0.41 | 0.57/1.97 | 0.50/0.78 |
