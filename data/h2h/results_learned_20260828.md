# Head-to-head 2026-08-28T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 24 fires, scored 13; excluded: {'08-28 map20260828-67083': 'no burnable growth', '08-28 map20260828-67765': 'no our run', '08-28 map20260828-72723': 'no our run', '08-28 map20260828-73413': 'no truth at T+12h', '08-28 map20260828-74148': 'no our run', '08-28 map20260828-74176': 'no our run', '08-28 map20260828-74544': 'no our run', '08-28 map20260828-74973': 'no our run', '08-28 map20260828-74976': 'no our run', '08-28 map20260828-75232': 'no our run', '08-28 map20260828-75247': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.302 | 0.260 |
| learned | 0.433 | 0.330 |
| buffer | 0.252 | 0.192 |
| pyre10 | 0.231 | 0.246 |
| pyre30 | 0.215 | 0.237 |
| pyre50 | 0.229 | 0.242 |
| pyre70 | 0.227 | 0.238 |
| pyre90 | 0.222 | 0.219 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.562 | 0.097 | 0.090 | 5.79 | 9.58 | 0.689 | 0.091 |
| learned | 0.683 | 0.118 | 0.112 | 5.79 | 9.58 | 0.854 | 0.123 |
| pyre10 | 0.160 | 0.204 | 0.099 | 0.79 | 0.52 | 0.186 | 0.119 |
| pyre30 | 0.208 | 0.123 | 0.084 | 1.70 | 0.89 | 0.246 | 0.114 |
| pyre50 | 0.290 | 0.168 | 0.119 | 1.73 | 1.21 | 0.316 | 0.128 |
| pyre70 | 0.344 | 0.147 | 0.115 | 2.34 | 1.91 | 0.367 | 0.113 |
| pyre90 | 0.413 | 0.114 | 0.098 | 3.63 | 3.51 | 0.418 | 0.102 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.073 [-0.088, +0.175], macro +0.018 [-0.076, +0.103], P(ours better, pooled) 0.797
- ours_minus_buffer: pooled +0.050 [-0.063, +0.124], macro +0.068 [-0.011, +0.142], P(ours better, pooled) 0.824
- learned_minus_pyre50: pooled +0.204 [+0.000, +0.345], macro +0.088 [-0.009, +0.192], P(ours better, pooled) 0.975
- learned_minus_buffer: pooled +0.181 [+0.039, +0.280], macro +0.138 [+0.057, +0.220], P(ours better, pooled) 0.999
- learned_minus_ours: pooled +0.131 [+0.024, +0.195], macro +0.070 [-0.014, +0.147], P(ours better, pooled) 0.991
- pyre50_minus_buffer: pooled -0.023 [-0.080, +0.083], macro +0.050 [-0.031, +0.147], P(ours better, pooled) 0.312

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260828-61855 | id-parker-lake | 0.68 | 1531 | 0.43 | 0.24 | 0.26 | 0.95/4.47 | 0.24/1.01 |
| map20260828-63715 | or-hagen | 0.67 | 165 | 0.28 | 0.07 | 0.00 | 0.50/3.56 | 0.07/0.44 |
| map20260828-65080 | id-wolf-creek | 1.28 | 1177 | 0.18 | 0.14 | 0.23 | 0.49/7.43 | 0.19/1.83 |
| map20260828-65682 | mt-silvertip | 2.03 | 233 | 0.28 | 0.24 | 0.36 | 0.87/20.57 | 0.24/1.08 |
| map20260828-66244 | id-little-weitas | 2.0 | 161 | 0.26 | 0.60 | 0.10 | 0.99/50.12 | 0.80/3.50 |
| map20260828-67885 | mt-nature-grove | 2.32 | 353 | 0.27 | 0.28 | 0.17 | 0.96/11.08 | 0.78/5.15 |
| map20260828-68716 | nm-whiskey | 1.97 | 1283 | 0.10 | 0.24 | 0.34 | 0.17/2.76 | 0.08/0.66 |
| map20260828-68722 | id-grotto | 1.28 | 684 | 0.41 | 0.32 | 0.34 | 0.94/9.58 | 0.33/1.02 |
| map20260828-69899 | ca-timber | 2.28 | 3583 | 0.40 | 0.16 | 0.28 | 0.27/0.42 | 0.28/2.32 |
| map20260828-70044 | or-austin | 0.65 | 139 | 0.02 | 0.00 | 0.00 | 0.29/16.86 | 0.01/3.91 |
| map20260828-73684 | mt-camp-creek | 2.02 | 1132 | 0.19 | 0.43 | 0.24 | 0.86/7.00 | 0.51/1.21 |
| map20260828-73980 | or-mcculley | 0.67 | 666 | 0.25 | 0.25 | 0.15 | 0.76/11.14 | 0.42/1.84 |
| map20260828-74030 | id-silver | 0.68 | 239 | 0.29 | 0.17 | 0.03 | 0.91/14.48 | 0.16/0.77 |
