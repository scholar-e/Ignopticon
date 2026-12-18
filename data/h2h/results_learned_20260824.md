# Head-to-head 2026-08-24T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 32 fires, scored 22; excluded: {'08-24 map20260824-63960': 'no our run', '08-24 map20260824-65395': 'no our run', '08-24 map20260824-67885': 'no truth at T+12h', '08-24 map20260824-69872': 'no our run', '08-24 map20260824-73030': 'no truth at T+12h', '08-24 map20260824-73413': 'no truth at T+12h', '08-24 map20260824-73618': 'no truth at T+12h', '08-24 map20260824-73891': 'no our run', '08-24 map20260824-74148': 'no our run', '08-24 map20260824-74176': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.334 | 0.306 |
| learned | 0.426 | 0.347 |
| buffer | 0.342 | 0.243 |
| pyre10 | 0.321 | 0.229 |
| pyre30 | 0.313 | 0.217 |
| pyre50 | 0.293 | 0.211 |
| pyre70 | 0.315 | 0.217 |
| pyre90 | 0.305 | 0.210 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.383 | 0.133 | 0.109 | 2.88 | 3.08 | 0.640 | 0.142 |
| learned | 0.469 | 0.163 | 0.137 | 2.88 | 3.08 | 0.684 | 0.160 |
| pyre10 | 0.128 | 0.254 | 0.093 | 0.50 | 0.63 | 0.151 | 0.078 |
| pyre30 | 0.183 | 0.221 | 0.111 | 0.83 | 0.84 | 0.194 | 0.080 |
| pyre50 | 0.207 | 0.172 | 0.103 | 1.20 | 1.25 | 0.232 | 0.081 |
| pyre70 | 0.241 | 0.168 | 0.110 | 1.43 | 1.41 | 0.265 | 0.089 |
| pyre90 | 0.305 | 0.124 | 0.097 | 2.45 | 4.03 | 0.341 | 0.083 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.041 [-0.001, +0.134], macro +0.095 [+0.050, +0.147], P(ours better, pooled) 0.973
- ours_minus_buffer: pooled -0.007 [-0.068, +0.085], macro +0.063 [-0.006, +0.144], P(ours better, pooled) 0.416
- learned_minus_pyre50: pooled +0.133 [+0.051, +0.264], macro +0.136 [+0.070, +0.206], P(ours better, pooled) 1.000
- learned_minus_buffer: pooled +0.084 [+0.031, +0.168], macro +0.104 [+0.032, +0.182], P(ours better, pooled) 0.997
- learned_minus_ours: pooled +0.092 [+0.023, +0.181], macro +0.041 [-0.011, +0.097], P(ours better, pooled) 0.995
- pyre50_minus_buffer: pooled -0.049 [-0.126, +0.003], macro -0.032 [-0.102, +0.040], P(ours better, pooled) 0.033

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260824-61855 | id-parker-lake | 0.78 | 223 | 0.48 | 0.43 | 0.00 | 0.57/12.23 | 0.64/5.00 |
| map20260824-63368 | wa-three-queens | 0.78 | 1247 | 0.33 | 0.19 | 0.40 | 0.49/2.26 | 0.21/1.12 |
| map20260824-63369 | wa-little-giant | 0.78 | 1168 | 0.40 | 0.29 | 0.10 | 0.83/2.87 | 0.24/0.45 |
| map20260824-63588 | or-paradise | 0.78 | 3431 | 0.23 | 0.31 | 0.30 | 0.26/1.20 | 0.13/0.24 |
| map20260824-63715 | or-hagen | 1.07 | 1497 | 0.55 | 0.11 | 0.07 | 0.55/0.93 | 0.14/1.21 |
| map20260824-64659 | wa-border-2 | 1.68 | 164 | 0.01 | 0.00 | 0.00 | 0.82/118.33 | 0.07/5.02 |
| map20260824-65080 | id-cascade-three-links | 1.07 | 264 | 0.21 | 0.10 | 0.00 | 0.97/55.45 | 0.62/22.27 |
| map20260824-65489 | or-grasshopper | 1.68 | 163 | 0.02 | 0.01 | 0.00 | 0.02/3.93 | 0.01/0.99 |
| map20260824-66244 | id-little-weitas | 1.68 | 253 | 0.40 | 0.23 | 0.22 | 0.99/29.77 | 0.24/1.57 |
| map20260824-66433 | wa-sinlahekin | 0.78 | 534 | 0.30 | 0.26 | 0.24 | 0.37/2.58 | 0.06/0.33 |
| map20260824-67083 | id-moose-mountain | 1.07 | 42 | 0.12 | 0.00 | 0.00 | 0.93/56.79 | 0.24/14.83 |
| map20260824-68722 | id-grotto | 1.07 | 656 | 0.27 | 0.16 | 0.27 | 0.81/5.89 | 0.16/1.01 |
| map20260824-69899 | ca-timber | 1.03 | 5506 | 0.33 | 0.29 | 0.48 | 0.50/2.31 | 0.68/3.33 |
| map20260824-70044 | or-austin | 1.07 | 13613 | 0.35 | 0.35 | 0.35 | 0.08/0.13 | 0.06/0.07 |
| map20260824-71439 | wa-sisi | 0.77 | 91 | 0.12 | 0.00 | 0.00 | 0.96/45.64 | 0.37/9.90 |
| map20260824-71492 | ut-slough-canyon | 1.67 | 432 | 0.35 | 0.03 | 0.27 | 0.50/3.30 | 0.31/10.18 |
| map20260824-72723 | id-crooked | 1.68 | 2379 | 0.32 | 0.14 | 0.34 | 0.51/2.16 | 0.18/1.30 |
| map20260824-73684 | mt-camp-creek | 1.1 | 1507 | 0.26 | 0.21 | 0.34 | 0.91/4.50 | 0.25/1.31 |
| map20260824-73900 | wa-thunder-creek | 0.77 | 345 | 0.37 | 0.16 | 0.63 | 0.86/6.50 | 0.19/1.33 |
| map20260824-73980 | or-north-pole | 0.75 | 3661 | 0.32 | 0.38 | 0.39 | 0.58/2.65 | 0.11/0.33 |
| map20260824-74030 | id-silver | 2.43 | 204 | 0.50 | 0.49 | 0.45 | 0.89/2.86 | 0.13/0.22 |
| map20260824-74034 | wa-goat | 1.68 | 748 | 0.48 | 0.50 | 0.51 | 0.68/1.61 | 0.05/0.22 |
