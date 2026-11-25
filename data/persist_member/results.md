# Persistence picks the member, frozen 2026-11-24T22:50:51+00:00 (pick_cut, alpha 1.5; picked on Aug 2, in-sample)

Aug 3-5, uncontained multiday fire-days with observed burnable growth: n = 97 (6 without a rate -> adj1).

| arm | pooled IoU | pooled recall | pooled precision | area ratio pooled | mean IoU |
|---|---|---|---|---|---|
| control (adj1) | 0.153 | 0.388 | 0.201 | 1.93 | 0.161 |
| persist_size (alpha 3.0, entry 39) | 0.150 | 0.377 | 0.199 | 1.90 | 0.162 |
| persist_member (pick_cut, alpha 1.5) | 0.157 | 0.268 | 0.274 | 0.98 | 0.157 |
| oracle area (adj1 order) | 0.182 | 0.309 | 0.309 | 1.00 | 0.206 |

Mean IoU persist_member - control (adj1): -0.004 [-0.024, +0.017], better on 47, worse on 41

Mean IoU persist_member - persist_size (alpha 3.0, entry 39): -0.005 [-0.016, +0.007], better on 45, worse on 43

Members picked: {'moist+2': 60, 'moist-2': 8, 'wd-20-ws0.75': 5, 'wd+20-ws0.75': 5, 'wd-20-ws1.25': 4, 'wd-20-ws1': 3, 'wd+20-ws1.25': 2, 'wd+20-ws1': 1, 'wd+0-ws0.75': 1, 'adj1': 1, 'wd+0-ws1.25': 1}
