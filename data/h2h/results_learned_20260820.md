# Head-to-head 2026-08-20T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 24 fires, scored 20; excluded: {'08-20 map20260820-68718': 'no truth at T+12h', '08-20 map20260820-69592': 'no truth at T+12h', '08-20 map20260820-72985': 'no truth at T+12h', '08-20 map20260820-73040': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.387 | 0.368 |
| learned | 0.430 | 0.414 |
| buffer | 0.303 | 0.244 |
| pyre10 | 0.314 | 0.281 |
| pyre30 | 0.327 | 0.286 |
| pyre50 | 0.313 | 0.287 |
| pyre70 | 0.304 | 0.297 |
| pyre90 | 0.296 | 0.292 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.550 | 0.143 | 0.128 | 3.84 | 3.95 | 0.730 | 0.173 |
| learned | 0.592 | 0.154 | 0.139 | 3.84 | 3.95 | 0.759 | 0.186 |
| pyre10 | 0.308 | 0.206 | 0.141 | 1.50 | 1.35 | 0.319 | 0.125 |
| pyre30 | 0.449 | 0.186 | 0.152 | 2.41 | 1.94 | 0.408 | 0.129 |
| pyre50 | 0.482 | 0.137 | 0.119 | 3.53 | 2.11 | 0.441 | 0.123 |
| pyre70 | 0.571 | 0.103 | 0.096 | 5.54 | 3.60 | 0.522 | 0.130 |
| pyre90 | 0.645 | 0.063 | 0.061 | 10.24 | 3.20 | 0.578 | 0.125 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.074 [+0.033, +0.130], macro +0.081 [+0.035, +0.124], P(ours better, pooled) 1.000
- ours_minus_buffer: pooled +0.084 [+0.052, +0.132], macro +0.124 [+0.054, +0.215], P(ours better, pooled) 1.000
- learned_minus_pyre50: pooled +0.117 [+0.080, +0.168], macro +0.127 [+0.075, +0.182], P(ours better, pooled) 1.000
- learned_minus_buffer: pooled +0.127 [+0.084, +0.171], macro +0.170 [+0.095, +0.255], P(ours better, pooled) 1.000
- learned_minus_ours: pooled +0.043 [-0.016, +0.085], macro +0.046 [-0.004, +0.098], P(ours better, pooled) 0.925
- pyre50_minus_buffer: pooled +0.010 [-0.038, +0.041], macro +0.043 [-0.014, +0.115], P(ours better, pooled) 0.699

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260820-61855 | id-upper-smith | 16.0 | 144 | 0.78 | 0.57 | 0.00 | 0.99/19.37 | 0.97/9.91 |
| map20260820-63368 | wa-three-queens | 6.82 | 3416 | 0.51 | 0.43 | 0.43 | 0.36/0.50 | 0.04/0.04 |
| map20260820-63369 | wa-little-giant | 0.43 | 1378 | 0.32 | 0.27 | 0.20 | 0.68/2.81 | 0.23/0.58 |
| map20260820-63588 | or-paradise | 14.33 | 1838 | 0.30 | 0.13 | 0.22 | 0.74/4.72 | 0.34/3.30 |
| map20260820-63715 | or-hagen | 3.17 | 1985 | 0.23 | 0.11 | 0.14 | 0.50/3.11 | 0.05/0.29 |
| map20260820-64659 | wa-border-2 | 0.45 | 2678 | 0.36 | 0.37 | 0.26 | 0.69/2.55 | 0.24/0.53 |
| map20260820-65080 | id-cascade-three-links | 3.18 | 182 | 0.12 | 0.00 | 0.08 | 0.99/117.07 | 0.15/12.19 |
| map20260820-65489 | or-grasshopper | 13.73 | 189 | 0.20 | 0.20 | 0.00 | 0.32/3.88 | 0.37/3.27 |
| map20260820-65718 | wa-high-lava | 1.5 | 94 | 0.43 | 0.18 | 0.00 | 0.93/4.50 | 0.57/8.74 |
| map20260820-66244 | id-little-weitas | 1.18 | 157 | 0.16 | 0.34 | 0.24 | 0.98/71.71 | 0.89/7.59 |
| map20260820-66433 | wa-sinlahekin | 16.0 | 105 | 0.05 | 0.00 | 0.00 | 0.51/49.77 | 0.00/0.40 |
| map20260820-67083 | id-moose-mountain | 15.1 | 2345 | 0.61 | 0.42 | 0.43 | 0.94/3.20 | 0.29/0.66 |
| map20260820-68722 | id-grotto | 1.18 | 762 | 0.56 | 0.66 | 0.63 | 0.87/4.02 | 0.21/0.22 |
| map20260820-69899 | ca-timber | 1.13 | 1576 | 0.56 | 0.44 | 0.40 | 0.68/1.79 | 0.40/0.96 |
| map20260820-70044 | or-austin | 1.18 | 3577 | 0.64 | 0.48 | 0.44 | 0.63/0.99 | 0.37/0.57 |
| map20260820-71439 | wa-cabin-creek | 1.18 | 1778 | 0.53 | 0.50 | 0.51 | 0.81/1.64 | 0.27/0.48 |
| map20260820-71765 | nv-shoshone | 14.37 | 11093 | 0.26 | 0.26 | 0.22 | 0.20/0.70 | 0.81/4.75 |
| map20260820-72723 | id-crooked | 1.17 | 192 | 0.20 | 0.13 | 0.19 | 0.90/31.27 | 0.82/16.62 |
| map20260820-72990 | mt-windmill | 1.5 | 1162 | 0.24 | 0.13 | 0.18 | 0.92/10.33 | 0.93/10.76 |
| map20260820-73030 | fl-movie-dome | 4.45 | 2387 | 0.30 | 0.13 | 0.32 | 0.96/11.54 | 0.86/17.07 |
