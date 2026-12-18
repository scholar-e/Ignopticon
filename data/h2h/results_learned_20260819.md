# Head-to-head 2026-08-19T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 20 fires, scored 18; excluded: {'08-19 map20260819-65718': 'no burnable growth', '08-19 map20260819-69592': 'no burnable growth'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.332 | 0.293 |
| learned | 0.417 | 0.382 |
| buffer | 0.321 | 0.265 |
| pyre10 | 0.322 | 0.295 |
| pyre30 | 0.325 | 0.306 |
| pyre50 | 0.306 | 0.283 |
| pyre70 | 0.295 | 0.269 |
| pyre90 | 0.229 | 0.235 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.526 | 0.114 | 0.103 | 4.63 | 4.40 | 0.587 | 0.123 |
| learned | 0.680 | 0.147 | 0.137 | 4.63 | 4.40 | 0.759 | 0.164 |
| pyre10 | 0.124 | 0.212 | 0.085 | 0.59 | 0.47 | 0.177 | 0.095 |
| pyre30 | 0.171 | 0.171 | 0.093 | 1.00 | 0.71 | 0.247 | 0.111 |
| pyre50 | 0.205 | 0.126 | 0.085 | 1.63 | 0.74 | 0.254 | 0.115 |
| pyre70 | 0.233 | 0.116 | 0.084 | 2.02 | 1.40 | 0.308 | 0.113 |
| pyre90 | 0.291 | 0.082 | 0.069 | 3.53 | 1.69 | 0.371 | 0.097 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.026 [-0.082, +0.113], macro +0.010 [-0.059, +0.078], P(ours better, pooled) 0.692
- ours_minus_buffer: pooled +0.011 [-0.071, +0.095], macro +0.029 [-0.044, +0.108], P(ours better, pooled) 0.576
- learned_minus_pyre50: pooled +0.111 [-0.009, +0.211], macro +0.099 [+0.013, +0.182], P(ours better, pooled) 0.966
- learned_minus_buffer: pooled +0.096 [+0.003, +0.192], macro +0.117 [+0.033, +0.208], P(ours better, pooled) 0.979
- learned_minus_ours: pooled +0.085 [+0.058, +0.112], macro +0.089 [+0.038, +0.139], P(ours better, pooled) 1.000
- pyre50_minus_buffer: pooled -0.014 [-0.079, +0.047], macro +0.018 [-0.049, +0.086], P(ours better, pooled) 0.327

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260819-61398 | wa-luna | 0.87 | 412 | 0.35 | 0.47 | 0.38 | 0.77/3.62 | 0.37/0.82 |
| map20260819-61855 | id-upper-smith | 0.87 | 52 | 0.40 | 0.29 | 0.00 | 1.00/32.08 | 0.38/1.27 |
| map20260819-63368 | wa-three-queens | 14.05 | 1074 | 0.26 | 0.12 | 0.21 | 0.20/0.86 | 0.00/0.52 |
| map20260819-63369 | wa-little-giant | 12.65 | 652 | 0.32 | 0.23 | 0.02 | 0.83/7.97 | 0.29/1.53 |
| map20260819-63588 | or-paradise | 14.05 | 1494 | 0.25 | 0.11 | 0.36 | 0.38/2.82 | 0.16/1.68 |
| map20260819-63715 | or-hagen | 14.05 | 926 | 0.27 | 0.11 | 0.09 | 0.63/5.17 | 0.42/5.30 |
| map20260819-64659 | wa-border-1 | 0.87 | 3590 | 0.41 | 0.24 | 0.24 | 0.68/2.49 | 0.02/0.07 |
| map20260819-65080 | id-cascade-three-links | 3.47 | 1886 | 0.23 | 0.52 | 0.37 | 0.29/2.90 | 0.34/0.44 |
| map20260819-65489 | or-grasshopper | 7.5 | 129 | 0.06 | 0.00 | 0.00 | 0.21/6.36 | 0.00/0.57 |
| map20260819-66244 | id-little-weitas | 1.78 | 658 | 0.44 | 0.67 | 0.68 | 0.56/7.62 | 0.23/0.34 |
| map20260819-66433 | wa-sinlahekin | 0.87 | 338 | 0.09 | 0.26 | 0.26 | 0.31/16.31 | 0.01/0.01 |
| map20260819-67083 | id-moose-mountain | 0.87 | 444 | 0.28 | 0.17 | 0.38 | 0.39/5.76 | 0.23/2.05 |
| map20260819-68718 | nm-frijoles | 2.5 | 360 | 0.09 | 0.20 | 0.13 | 0.99/67.30 | 0.88/34.89 |
| map20260819-68722 | id-grotto | 1.78 | 503 | 0.44 | 0.43 | 0.43 | 0.78/3.12 | 0.03/0.05 |
| map20260819-69004 | or-wrights-spring | 1.17 | 176 | 0.20 | 0.29 | 0.00 | 0.92/6.72 | 0.40/1.45 |
| map20260819-69899 | ca-timber | 0.83 | 800 | 0.39 | 0.15 | 0.35 | 0.61/3.04 | 0.31/2.04 |
| map20260819-70044 | or-austin | 2.53 | 1402 | 0.39 | 0.42 | 0.40 | 0.63/2.26 | 0.26/0.60 |
| map20260819-72723 | id-crooked | 1.18 | 2844 | 0.39 | 0.42 | 0.46 | 0.40/1.04 | 0.24/0.65 |
