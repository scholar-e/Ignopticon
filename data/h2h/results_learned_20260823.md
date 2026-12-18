# Head-to-head 2026-08-23T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 31 fires, scored 20; excluded: {'08-23 map20260823-61398': 'no our run', '08-23 map20260823-63960': 'no our run', '08-23 map20260823-64659': 'no our run', '08-23 map20260823-66244': 'no burnable growth', '08-23 map20260823-69004': 'no burnable growth', '08-23 map20260823-69872': 'no our run', '08-23 map20260823-71765': 'no our run', '08-23 map20260823-73030': 'no our run', '08-23 map20260823-73891': 'no truth at T+12h', '08-23 map20260823-73900': 'no our run', '08-23 map20260823-74176': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.385 | 0.325 |
| learned | 0.430 | 0.336 |
| buffer | 0.339 | 0.287 |
| pyre10 | 0.253 | 0.237 |
| pyre30 | 0.247 | 0.232 |
| pyre50 | 0.246 | 0.237 |
| pyre70 | 0.241 | 0.205 |
| pyre90 | 0.236 | 0.213 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.536 | 0.220 | 0.185 | 2.44 | 3.74 | 0.553 | 0.151 |
| learned | 0.586 | 0.241 | 0.206 | 2.44 | 3.74 | 0.616 | 0.164 |
| pyre10 | 0.082 | 0.125 | 0.052 | 0.65 | 0.72 | 0.136 | 0.086 |
| pyre30 | 0.096 | 0.090 | 0.049 | 1.07 | 0.96 | 0.166 | 0.091 |
| pyre50 | 0.124 | 0.113 | 0.063 | 1.09 | 1.17 | 0.240 | 0.108 |
| pyre70 | 0.175 | 0.069 | 0.052 | 2.54 | 1.76 | 0.282 | 0.100 |
| pyre90 | 0.221 | 0.089 | 0.067 | 2.49 | 2.52 | 0.318 | 0.081 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.139 [+0.015, +0.289], macro +0.088 [+0.020, +0.158], P(ours better, pooled) 0.996
- ours_minus_buffer: pooled +0.047 [-0.007, +0.105], macro +0.038 [-0.011, +0.089], P(ours better, pooled) 0.949
- learned_minus_pyre50: pooled +0.184 [+0.004, +0.397], macro +0.099 [+0.022, +0.178], P(ours better, pooled) 0.981
- learned_minus_buffer: pooled +0.092 [-0.016, +0.210], macro +0.049 [-0.008, +0.107], P(ours better, pooled) 0.932
- learned_minus_ours: pooled +0.045 [-0.019, +0.110], macro +0.011 [-0.033, +0.051], P(ours better, pooled) 0.869
- pyre50_minus_buffer: pooled -0.092 [-0.190, -0.011], macro -0.051 [-0.109, +0.006], P(ours better, pooled) 0.004

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260823-61855 | id-upper-smith | 1.37 | 163 | 0.43 | 0.08 | 0.18 | 0.66/19.04 | 0.16/2.10 |
| map20260823-63368 | wa-three-queens | 2.13 | 1081 | 0.45 | 0.16 | 0.27 | 0.38/0.80 | 0.13/0.85 |
| map20260823-63369 | wa-little-giant | 0.45 | 418 | 0.18 | 0.22 | 0.16 | 0.63/5.55 | 0.20/0.62 |
| map20260823-63588 | or-paradise | 0.75 | 754 | 0.28 | 0.21 | 0.20 | 0.39/2.01 | 0.16/0.59 |
| map20260823-63715 | or-hagen | 15.3 | 162 | 0.09 | 0.12 | 0.07 | 0.69/11.52 | 0.90/12.88 |
| map20260823-65080 | id-cascade-three-links | 2.1 | 3314 | 0.35 | 0.32 | 0.35 | 0.48/2.03 | 0.15/0.46 |
| map20260823-65489 | or-grasshopper | 0.75 | 98 | 0.01 | 0.03 | 0.03 | 0.01/3.82 | 0.00/0.52 |
| map20260823-66433 | wa-sinlahekin | 0.75 | 1067 | 0.38 | 0.14 | 0.12 | 0.33/0.75 | 0.01/0.03 |
| map20260823-67083 | id-moose-mountain | 2.13 | 206 | 0.10 | 0.01 | 0.15 | 0.62/23.02 | 0.11/3.85 |
| map20260823-68722 | id-grotto | 0.75 | 293 | 0.28 | 0.19 | 0.35 | 0.94/11.94 | 0.32/1.66 |
| map20260823-69899 | ca-timber | 0.72 | 2921 | 0.48 | 0.32 | 0.44 | 0.78/3.87 | 0.50/1.83 |
| map20260823-70044 | or-austin | 0.43 | 560 | 0.42 | 0.44 | 0.20 | 0.66/2.42 | 0.53/1.49 |
| map20260823-71439 | wa-sisi | 0.75 | 969 | 0.41 | 0.45 | 0.48 | 0.59/1.77 | 0.24/0.69 |
| map20260823-71492 | ut-slough-canyon | 2.1 | 726 | 0.29 | 0.04 | 0.42 | 0.50/4.03 | 0.33/7.02 |
| map20260823-72723 | id-crooked | 2.1 | 1556 | 0.71 | 0.46 | 0.62 | 0.92/2.60 | 0.53/1.73 |
| map20260823-73413 | mt-deer-creek | 1.37 | 4 | 0.00 | 0.00 | 0.00 | 0.00/200.25 | 0.00/106.75 |
| map20260823-73618 | fl-vulture | 16.47 | 9533 | 0.40 | 0.00 | 0.26 | 0.97/3.67 | 0.00/1.97 |
| map20260823-73684 | mt-camp-creek | 1.37 | 10679 | 0.32 | 0.32 | 0.32 | 0.04/0.14 | 0.00/0.00 |
| map20260823-73980 | or-north-pole | 0.77 | 3752 | 0.41 | 0.47 | 0.48 | 0.59/2.24 | 0.13/0.30 |
| map20260823-74034 | wa-goat | 2.12 | 215 | 0.50 | 0.76 | 0.62 | 0.87/4.18 | 0.40/0.46 |
