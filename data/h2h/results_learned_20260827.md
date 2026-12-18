# Head-to-head 2026-08-27T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 33 fires, scored 17; excluded: {'08-27 map20260827-65395': 'no our run', '08-27 map20260827-67765': 'no truth at T+12h', '08-27 map20260827-72723': 'no truth at T+12h', '08-27 map20260827-73413': 'no burnable growth', '08-27 map20260827-74148': 'no truth at T+12h', '08-27 map20260827-74176': 'no truth at T+12h', '08-27 map20260827-74177': 'no our run', '08-27 map20260827-74363': 'no truth at T+12h', '08-27 map20260827-74419': 'no truth at T+12h', '08-27 map20260827-74479': 'no our run', '08-27 map20260827-74541': 'no our run', '08-27 map20260827-74544': 'no truth at T+12h', '08-27 map20260827-74895': 'no our run', '08-27 map20260827-74973': 'no truth at T+12h', '08-27 map20260827-74976': 'no our run', '08-27 map20260827-75232': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.347 | 0.277 |
| learned | 0.363 | 0.298 |
| buffer | 0.289 | 0.237 |
| pyre10 | 0.272 | 0.211 |
| pyre30 | 0.285 | 0.231 |
| pyre50 | 0.279 | 0.213 |
| pyre70 | 0.296 | 0.225 |
| pyre90 | 0.266 | 0.210 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.707 | 0.108 | 0.103 | 6.55 | 6.01 | 0.663 | 0.107 |
| learned | 0.783 | 0.120 | 0.116 | 6.55 | 6.01 | 0.720 | 0.120 |
| pyre10 | 0.216 | 0.110 | 0.079 | 1.96 | 0.95 | 0.276 | 0.085 |
| pyre30 | 0.312 | 0.120 | 0.095 | 2.60 | 1.81 | 0.397 | 0.123 |
| pyre50 | 0.364 | 0.106 | 0.090 | 3.42 | 2.92 | 0.439 | 0.118 |
| pyre70 | 0.491 | 0.089 | 0.081 | 5.54 | 7.76 | 0.531 | 0.122 |
| pyre90 | 0.626 | 0.063 | 0.061 | 9.92 | 11.46 | 0.636 | 0.088 |

## Paired bootstrap over fires, rank recall difference (95% CI)

- ours_minus_pyre50: pooled +0.069 [-0.025, +0.155], macro +0.063 [-0.011, +0.138], P(ours better, pooled) 0.919
- ours_minus_buffer: pooled +0.058 [-0.043, +0.151], macro +0.040 [-0.025, +0.102], P(ours better, pooled) 0.860
- learned_minus_pyre50: pooled +0.085 [-0.004, +0.171], macro +0.085 [-0.004, +0.178], P(ours better, pooled) 0.969
- learned_minus_buffer: pooled +0.074 [-0.009, +0.149], macro +0.062 [-0.006, +0.135], P(ours better, pooled) 0.958
- learned_minus_ours: pooled +0.016 [-0.077, +0.132], macro +0.022 [-0.047, +0.094], P(ours better, pooled) 0.601
- pyre50_minus_buffer: pooled -0.011 [-0.069, +0.040], macro -0.023 [-0.088, +0.035], P(ours better, pooled) 0.327

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260827-61855 | id-parker-lake | 0.97 | 2491 | 0.59 | 0.41 | 0.29 | 0.91/4.06 | 0.27/0.50 |
| map20260827-63588 | or-paradise | 14.27 | 100 | 0.00 | 0.00 | 0.00 | 0.00/4.70 | 0.26/65.79 |
| map20260827-63715 | or-hagen | 15.65 | 527 | 0.16 | 0.01 | 0.00 | 0.16/0.16 | 0.52/7.35 |
| map20260827-65080 | id-cascade-three-links | 1.72 | 2065 | 0.49 | 0.20 | 0.26 | 0.74/3.38 | 0.19/0.91 |
| map20260827-65682 | mt-silvertip | 0.97 | 307 | 0.23 | 0.21 | 0.23 | 0.94/21.77 | 0.28/1.47 |
| map20260827-66244 | id-little-weitas | 1.72 | 21 | 0.14 | 0.19 | 0.00 | 0.95/246.81 | 0.90/16.38 |
| map20260827-67083 | id-moose-mountain | 1.72 | 1091 | 0.21 | 0.10 | 0.27 | 0.82/8.69 | 0.17/1.54 |
| map20260827-67885 | mt-nature-grove | 1.72 | 603 | 0.18 | 0.30 | 0.20 | 0.94/13.59 | 0.79/5.05 |
| map20260827-68716 | nm-whiskey | 1.97 | 348 | 0.56 | 0.14 | 0.54 | 0.89/17.33 | 0.53/7.32 |
| map20260827-68722 | id-grotto | 1.72 | 1287 | 0.17 | 0.43 | 0.35 | 0.25/2.55 | 0.48/1.21 |
| map20260827-69899 | ca-timber | 14.02 | 1204 | 0.24 | 0.17 | 0.21 | 0.87/16.77 | 0.84/14.52 |
| map20260827-70044 | or-austin | 14.87 | 868 | 0.01 | 0.08 | 0.25 | 0.01/1.09 | 0.40/5.82 |
| map20260827-71492 | ut-slough-canyon | 15.67 | 366 | 0.25 | 0.04 | 0.07 | 0.60/6.01 | 0.78/17.43 |
| map20260827-73684 | mt-camp-creek | 1.7 | 2230 | 0.37 | 0.43 | 0.41 | 0.65/2.91 | 0.27/0.38 |
| map20260827-73980 | or-mcculley | 14.87 | 1275 | 0.25 | 0.16 | 0.21 | 0.94/11.54 | 0.36/2.92 |
| map20260827-74030 | id-silver | 2.03 | 789 | 0.28 | 0.23 | 0.22 | 0.66/7.68 | 0.03/0.06 |
| map20260827-75247 | id-dudley | 2.03 | 1227 | 0.58 | 0.53 | 0.50 | 0.93/2.32 | 0.38/0.55 |
