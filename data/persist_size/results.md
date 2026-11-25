# Persistence sizing, alpha = 3.0 (frozen 2026-11-24T10:33:10+00:00, picked on Aug 2 in-sample)

Growth on burnable cells vs FEDS +12 h. pooled = sums over fires; IoU mean = per fire. Diff = persist - control, 95% fire-day bootstrap.


## Aug 3-5 (multi-day): n = 97 fire-days (6 fallback to control)

| arm | pooled IoU | pooled recall | pooled precision | area ratio pooled | area ratio median | mean IoU |
|---|---|---|---|---|---|---|
| control | 0.153 | 0.388 | 0.201 | 1.93 | 2.89 | 0.161 |
| persist | 0.150 | 0.377 | 0.199 | 1.90 | 1.71 | 0.162 |
| oracle | 0.182 | 0.309 | 0.309 | 1.00 | 1.00 | 0.206 |

Mean IoU persist - control: +0.001 [-0.020, +0.023], better on 46, worse on 44

## Aug 12-14 (PyreCast h2h): n = 33 fire-days (1 fallback to control)

| arm | pooled IoU | pooled recall | pooled precision | area ratio pooled | area ratio median | mean IoU |
|---|---|---|---|---|---|---|
| control | 0.143 | 0.487 | 0.169 | 2.89 | 3.42 | 0.131 |
| persist | 0.155 | 0.521 | 0.181 | 2.88 | 2.93 | 0.152 |
| oracle | 0.196 | 0.327 | 0.327 | 1.00 | 1.00 | 0.176 |

Mean IoU persist - control: +0.021 [+0.001, +0.043], better on 21, worse on 9
