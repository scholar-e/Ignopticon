# Head-to-head 2026-08-29T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 22 fires, scored 12; excluded: {'08-29 map20260829-61398': 'no truth at T+12h', '08-29 map20260829-61855': 'no truth at T+12h', '08-29 map20260829-63588': 'no burnable growth', '08-29 map20260829-65682': 'no burnable growth', '08-29 map20260829-67083': 'no burnable growth', '08-29 map20260829-73684': 'no truth at T+12h', '08-29 map20260829-74030': 'no truth at T+12h', '08-29 map20260829-74034': 'no our run', '08-29 map20260829-74148': 'no our run', '08-29 map20260829-75247': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.278 | 0.172 |
| learned | 0.292 | 0.204 |
| buffer | 0.198 | 0.183 |
| pyre10 | 0.190 | 0.130 |
| pyre30 | 0.198 | 0.135 |
| pyre50 | 0.185 | 0.133 |
| pyre70 | 0.203 | 0.137 |
| pyre90 | 0.181 | 0.122 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.482 | 0.088 | 0.081 | 5.47 | 6.57 | 0.540 | 0.094 |
| learned | 0.498 | 0.091 | 0.083 | 5.47 | 6.57 | 0.656 | 0.103 |
| pyre10 | 0.166 | 0.041 | 0.034 | 4.08 | 2.47 | 0.239 | 0.050 |
| pyre30 | 0.233 | 0.044 | 0.039 | 5.26 | 2.68 | 0.288 | 0.057 |
| pyre50 | 0.312 | 0.040 | 0.037 | 7.77 | 3.29 | 0.336 | 0.063 |
| pyre70 | 0.382 | 0.034 | 0.032 | 11.24 | 7.83 | 0.403 | 0.060 |
| pyre90 | 0.433 | 0.036 | 0.035 | 11.94 | 6.39 | 0.422 | 0.059 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.093 [+0.015, +0.172], macro +0.039 [-0.009, +0.096], P(ours better, pooled) 0.989
- ours_minus_buffer: pooled +0.081 [-0.038, +0.184], macro -0.011 [-0.084, +0.070], P(ours better, pooled) 0.880
- learned_minus_pyre50: pooled +0.107 [+0.036, +0.199], macro +0.071 [+0.023, +0.129], P(ours better, pooled) 1.000
- learned_minus_buffer: pooled +0.094 [-0.008, +0.171], macro +0.021 [-0.047, +0.087], P(ours better, pooled) 0.963
- learned_minus_ours: pooled +0.014 [-0.027, +0.067], macro +0.032 [-0.002, +0.069], P(ours better, pooled) 0.742
- pyre50_minus_buffer: pooled -0.013 [-0.095, +0.080], macro -0.050 [-0.101, +0.007], P(ours better, pooled) 0.353

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260829-63715 | or-hagen | 0.97 | 126 | 0.06 | 0.02 | 0.00 | 0.06/1.49 | 0.02/1.19 |
| map20260829-65080 | id-cascade-three-links | 0.97 | 87 | 0.02 | 0.07 | 0.25 | 0.24/49.92 | 0.26/27.39 |
| map20260829-66244 | id-little-weitas | 2.33 | 2 | 0.00 | 0.00 | 0.00 | 1.00/4077.00 | 0.00/15.50 |
| map20260829-67885 | mt-nature-grove | 0.97 | 12 | 0.00 | 0.00 | 0.00 | 1.00/107.17 | 0.75/43.58 |
| map20260829-68716 | nm-whiskey | 2.28 | 117 | 0.19 | 0.18 | 0.34 | 0.86/58.38 | 0.98/40.91 |
| map20260829-68722 | id-grotto | 0.97 | 492 | 0.10 | 0.22 | 0.22 | 0.13/4.25 | 0.03/0.40 |
| map20260829-69899 | ca-timber | 1.53 | 1192 | 0.25 | 0.11 | 0.24 | 0.41/2.55 | 0.35/4.34 |
| map20260829-70044 | or-austin | 0.65 | 1630 | 0.17 | 0.14 | 0.16 | 0.09/0.18 | 0.05/0.37 |
| map20260829-72723 | id-crooked | 1.57 | 2038 | 0.50 | 0.39 | 0.22 | 0.88/1.97 | 0.60/1.67 |
| map20260829-73980 | or-mcculley | 0.97 | 1449 | 0.45 | 0.17 | 0.27 | 0.74/2.15 | 0.24/1.46 |
| map20260829-74177 | id-scimitar | 0.97 | 183 | 0.28 | 0.27 | 0.42 | 0.82/9.88 | 0.44/2.25 |
| map20260829-74973 | nv-mcconnell | 1.57 | 1436 | 0.05 | 0.02 | 0.07 | 0.26/8.89 | 0.30/33.67 |
