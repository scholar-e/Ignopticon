# Head-to-head 2026-08-22T12:00 (ours adj1 control vs PyreCast), +12 h, FEDS truth

Manifest 4 fires, scored 2; excluded: {'08-22 map20260822-68718': 'no our run', '08-22 map20260822-73030': 'no our run'}

## Ranking at equal area (recall of top-N, N = observed growth cells)

| method | pooled | macro |
|---|---|---|
| ours | 0.239 | 0.236 |
| learned | 0.256 | 0.283 |
| buffer | 0.254 | 0.283 |
| pyre10 | 0.248 | 0.286 |
| pyre30 | 0.217 | 0.219 |
| pyre50 | 0.147 | 0.201 |
| pyre70 | 0.217 | 0.213 |
| pyre90 | 0.127 | 0.128 |

## Threshold metrics at each model's own calibration (pooled over fires)

| model | recall | precision | IoU | area ratio (pooled) | area ratio (median) | macro recall | macro IoU |
|---|---|---|---|---|---|---|---|
| ours | 0.849 | 0.169 | 0.164 | 5.02 | 4.03 | 0.633 | 0.134 |
| learned | 0.890 | 0.177 | 0.174 | 5.02 | 4.03 | 0.679 | 0.148 |
| pyre10 | 0.021 | 0.231 | 0.019 | 0.09 | 0.20 | 0.066 | 0.054 |
| pyre30 | 0.025 | 0.112 | 0.021 | 0.23 | 0.48 | 0.081 | 0.049 |
| pyre50 | 0.035 | 0.061 | 0.023 | 0.57 | 0.68 | 0.113 | 0.070 |
| pyre70 | 0.042 | 0.151 | 0.034 | 0.28 | 0.67 | 0.136 | 0.069 |
| pyre90 | 0.061 | 0.054 | 0.030 | 1.12 | 2.39 | 0.195 | 0.040 |

## Per fire (rank recall at observed area; threshold recall / area ratio)

| fire | slug | lag h | obs cells | ours rank | pyre50 rank | buffer rank | ours rec/ratio | pyre50 rec/ratio |
|---|---|---|---|---|---|---|---|---|
| map20260822-65080 | id-cascade-three-links | 1.8 | 1799 | 0.23 | 0.28 | 0.32 | 0.32/2.59 | 0.23/0.83 |
| map20260822-73618 | fl-cane-patch | 17.85 | 9727 | 0.24 | 0.12 | 0.24 | 0.95/5.47 | 0.00/0.52 |
