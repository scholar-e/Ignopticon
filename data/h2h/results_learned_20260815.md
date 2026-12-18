# Head-to-head 2026-08-15T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 11 fires, scored 10; excluded: {'08-15 map20260815-65718': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.311 | 0.152 |
| learned | 0.414 | 0.221 |
| buffer | 0.393 | 0.160 |
| pyre10 | 0.416 | 0.156 |
| pyre30 | 0.414 | 0.153 |
| pyre50 | 0.420 | 0.159 |
| pyre70 | 0.333 | 0.132 |
| pyre90 | 0.283 | 0.101 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.431 | 0.044 | 0.041 | 9.84 | 30.20 | 0.474 | 0.040 |
| learned | 0.655 | 0.067 | 0.064 | 9.84 | 30.20 | 0.556 | 0.074 |
| pyre10 | 0.260 | 0.305 | 0.163 | 0.85 | 1.97 | 0.190 | 0.064 |
| pyre30 | 0.315 | 0.268 | 0.169 | 1.18 | 2.77 | 0.285 | 0.072 |
| pyre50 | 0.444 | 0.183 | 0.149 | 2.43 | 4.37 | 0.281 | 0.061 |
| pyre70 | 0.518 | 0.139 | 0.123 | 3.72 | 6.93 | 0.322 | 0.050 |
| pyre90 | 0.554 | 0.098 | 0.091 | 5.67 | 6.22 | 0.354 | 0.038 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled -0.109 [-0.246, +0.024], macro -0.007 [-0.099, +0.088], P(ours better, pooled) 0.142
- ours_minus_buffer: pooled -0.081 [-0.184, +0.022], macro -0.007 [-0.085, +0.085], P(ours better, pooled) 0.130
- learned_minus_pyre50: pooled -0.006 [-0.152, +0.205], macro +0.062 [-0.017, +0.139], P(ours better, pooled) 0.501
- learned_minus_buffer: pooled +0.021 [-0.092, +0.208], macro +0.061 [-0.008, +0.142], P(ours better, pooled) 0.648
- learned_minus_ours: pooled +0.102 [+0.054, +0.276], macro +0.069 [-0.027, +0.167], P(ours better, pooled) 0.999
- pyre50_minus_buffer: pooled +0.027 [-0.026, +0.062], macro -0.000 [-0.025, +0.023], P(ours better, pooled) 0.812

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260815-61398 | wa-luna | 0.53 | 13 | 0.00 | 0.00 | 0.00 | 0.54/52.23 | 0.08/34.15 |
| map20260815-63374 | or-0722-rosenbaum | 1.6 | 170 | 0.02 | 0.00 | 0.06 | 1.00/208.89 | 0.00/4.22 |
| map20260815-63715 | or-hagen | 1.28 | 440 | 0.10 | 0.09 | 0.16 | 0.47/8.17 | 0.10/1.20 |
| map20260815-65080 | id-cascade-three-links | 1.6 | 1 | 0.00 | 0.00 | 0.00 | 0.00/2761.00 | 0.00/640.00 |
| map20260815-66244 | id-little-weitas | 1.32 | 17 | 0.35 | 0.00 | 0.00 | 1.00/371.71 | 0.53/28.82 |
| map20260815-66433 | wa-sinlahekin | 1.32 | 491 | 0.09 | 0.12 | 0.09 | 0.22/4.34 | 0.02/0.11 |
| map20260815-67083 | id-moose-mountain | 1.32 | 578 | 0.22 | 0.40 | 0.37 | 0.71/6.70 | 0.23/0.76 |
| map20260815-68718 | nm-frijoles | 2.18 | 2686 | 0.26 | 0.54 | 0.47 | 0.05/0.57 | 0.88/4.51 |
| map20260815-69592 | ca-mp18 | 1.28 | 2717 | 0.47 | 0.45 | 0.44 | 0.74/4.72 | 0.21/0.42 |
| map20260815-70044 | or-austin | 1.28 | 4 | 0.00 | 0.00 | 0.00 | 0.00/197.25 | 0.75/172.50 |
