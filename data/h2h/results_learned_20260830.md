# Head-to-head 2026-08-30T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 31 fires, scored 1; excluded: {'08-30 map20260830-61855': 'no our run', '08-30 map20260830-63368': 'no truth at T+12h', '08-30 map20260830-63369': 'no truth at T+12h', '08-30 map20260830-63588': 'no truth at T+12h', '08-30 map20260830-63715': 'no truth at T+12h', '08-30 map20260830-65080': 'no truth at T+12h', '08-30 map20260830-65682': 'no truth at T+12h', '08-30 map20260830-66244': 'no truth at T+12h', '08-30 map20260830-66433': 'no our run', '08-30 map20260830-67083': 'no truth at T+12h', '08-30 map20260830-67885': 'no truth at T+12h', '08-30 map20260830-68716': 'no truth at T+12h', '08-30 map20260830-68722': 'no truth at T+12h', '08-30 map20260830-69899': 'no truth at T+12h', '08-30 map20260830-70044': 'no truth at T+12h', '08-30 map20260830-71439': 'no truth at T+12h', '08-30 map20260830-72723': 'no truth at T+12h', '08-30 map20260830-73684': 'no our run', '08-30 map20260830-73980': 'no truth at T+12h', '08-30 map20260830-74030': 'no our run', '08-30 map20260830-74034': 'no our run', '08-30 map20260830-74177': 'no truth at T+12h', '08-30 map20260830-74581': 'no our run', '08-30 map20260830-74973': 'no truth at T+12h', '08-30 map20260830-75225': 'no truth at T+12h', '08-30 map20260830-75232': 'no our run', '08-30 map20260830-75247': 'no our run', '08-30 map20260830-75857': 'no truth at T+12h', '08-30 map20260830-75947': 'no our run', '08-30 map20260830-76190': 'no truth at T+12h'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.050 | 0.050 |
| learned | 0.067 | 0.067 |
| buffer | 0.000 | 0.000 |
| pyre10 | 0.383 | 0.383 |
| pyre30 | 0.400 | 0.400 |
| pyre50 | 0.117 | 0.117 |
| pyre70 | 0.433 | 0.433 |
| pyre90 | 0.383 | 0.383 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 1.000 | 0.002 | 0.002 | 410.57 | 410.57 | 1.000 | 0.002 |
| learned | 1.000 | 0.002 | 0.002 | 410.57 | 410.57 | 1.000 | 0.002 |
| pyre10 | 0.900 | 0.074 | 0.073 | 12.17 | 12.17 | 0.900 | 0.073 |
| pyre30 | 0.900 | 0.021 | 0.021 | 43.68 | 43.68 | 0.900 | 0.021 |
| pyre50 | 0.900 | 0.045 | 0.045 | 19.90 | 19.90 | 0.900 | 0.045 |
| pyre70 | 0.900 | 0.011 | 0.011 | 81.05 | 81.05 | 0.900 | 0.011 |
| pyre90 | 0.900 | 0.032 | 0.032 | 27.87 | 27.87 | 0.900 | 0.032 |

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260830-74363 | tx-ross | 3.5 | 60 | 0.05 | 0.12 | 0.00 | 1.00/410.57 | 0.90/19.90 |
