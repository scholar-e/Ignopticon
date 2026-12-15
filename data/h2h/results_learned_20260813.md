# Head-to-head 2026-08-13T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 28 fires, scored 9; excluded: {'08-13 map20260813-61855': 'no our run', '08-13 map20260813-63368': 'no burnable growth', '08-13 map20260813-63369': 'no burnable growth', '08-13 map20260813-63960': 'no our run', '08-13 map20260813-65080': 'no truth at T+12h', '08-13 map20260813-65395': 'no truth at T+12h', '08-13 map20260813-65682': 'no our run', '08-13 map20260813-65995': 'no truth at T+12h', '08-13 map20260813-66204': 'no truth at T+12h', '08-13 map20260813-66244': 'no our run', '08-13 map20260813-66433': 'no our run', '08-13 map20260813-66510': 'no truth at T+12h', '08-13 map20260813-67083': 'no truth at T+12h', '08-13 map20260813-67572': 'no truth at T+12h', '08-13 map20260813-67765': 'no truth at T+12h', '08-13 map20260813-68722': 'no truth at T+12h', '08-13 map20260813-69872': 'no truth at T+12h', '08-13 map20260813-69899': 'no truth at T+12h', '08-13 map20260813-70286': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.233 | 0.223 |
| learned | 0.294 | 0.196 |
| buffer | 0.171 | 0.130 |
| pyre10 | 0.115 | 0.150 |
| pyre30 | 0.124 | 0.186 |
| pyre50 | 0.116 | 0.171 |
| pyre70 | 0.098 | 0.139 |
| pyre90 | 0.098 | 0.139 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.271 | 0.101 | 0.080 | 2.68 | 6.59 | 0.520 | 0.087 |
| learned | 0.313 | 0.117 | 0.093 | 2.68 | 6.59 | 0.533 | 0.081 |
| pyre10 | 0.094 | 0.096 | 0.050 | 0.98 | 1.41 | 0.190 | 0.091 |
| pyre30 | 0.134 | 0.084 | 0.054 | 1.60 | 1.59 | 0.274 | 0.102 |
| pyre50 | 0.180 | 0.088 | 0.063 | 2.03 | 3.19 | 0.325 | 0.094 |
| pyre70 | 0.259 | 0.082 | 0.066 | 3.17 | 5.14 | 0.349 | 0.069 |
| pyre90 | 0.190 | 0.054 | 0.044 | 3.53 | 9.60 | 0.344 | 0.053 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.117 [+0.037, +0.140], macro +0.052 [-0.014, +0.099], P(ours better, pooled) 1.000
- ours_minus_buffer: pooled +0.062 [+0.012, +0.232], macro +0.093 [+0.028, +0.165], P(ours better, pooled) 0.997
- learned_minus_pyre50: pooled +0.178 [-0.122, +0.263], macro +0.025 [-0.081, +0.123], P(ours better, pooled) 0.824
- learned_minus_buffer: pooled +0.123 [-0.087, +0.231], macro +0.066 [-0.033, +0.169], P(ours better, pooled) 0.912
- learned_minus_ours: pooled +0.061 [-0.162, +0.124], macro -0.027 [-0.106, +0.044], P(ours better, pooled) 0.697
- pyre50_minus_buffer: pooled -0.055 [-0.123, +0.150], macro +0.041 [-0.034, +0.114], P(ours better, pooled) 0.334

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260813-61398 | wa-luna | 14.58 | 1173 | 0.46 | 0.45 | 0.39 | 0.27/0.44 | 0.50/1.21 |
| map20260813-63588 | or-paradise | 0.68 | 28 | 0.11 | 0.00 | 0.04 | 0.21/45.18 | 0.07/27.71 |
| map20260813-63962 | wa-ptarmigan | 2.35 | 156 | 0.12 | 0.06 | 0.01 | 0.25/6.59 | 0.10/3.69 |
| map20260813-64659 | wa-border-1 | 2.35 | 1461 | 0.43 | 0.33 | 0.12 | 0.85/3.82 | 0.29/0.53 |
| map20260813-65489 | or-grasshopper | 15.52 | 8030 | 0.15 | 0.01 | 0.14 | 0.07/0.32 | 0.06/1.81 |
| map20260813-68718 | nm-frijoles | 2.3 | 44 | 0.00 | 0.18 | 0.00 | 1.00/215.64 | 0.82/27.45 |
| map20260813-69004 | or-wrights-spring | 0.65 | 138 | 0.18 | 0.10 | 0.00 | 0.85/17.59 | 0.33/15.10 |
| map20260813-69592 | ca-mp18 | 0.65 | 1038 | 0.40 | 0.31 | 0.26 | 0.95/9.67 | 0.58/3.19 |
| map20260813-70044 | or-austin | 0.65 | 548 | 0.16 | 0.10 | 0.22 | 0.24/1.57 | 0.18/1.84 |
