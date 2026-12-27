# September test of base + hot + grow (entry 59), models frozen 2026-12-27T04:55:49+00:00

Sampled 240, runs completed 103, scorable 49 fire-days of 17 fires on 23 issue days.

| excluded because | fire-days |
|---|---|
| run failed: ValueError('no associated VIIRS hot cells in 6 h before issue') | 137 |
| no exact +12 h FEDS perimeter or none at/before issue | 39 |
| no observed burnable growth in domain at +12 h | 15 |

## Primary: mean IoU at the observed area (base 0.2010, new 0.2131); interval resamples fires

- new - base: +0.0121 [-0.0090, +0.0319], better 23, worse 15

**Decision: keep the current model.** (Rule: primary interval above 0 and persistence-area difference not negative.)

## Secondary

- persistence area (base 0.1331, new 0.1287), new - base, days resampled: -0.0045 [-0.0107, +0.0022], better 14, worse 16
- observed area, new - base, days resampled: +0.0121 [-0.0050, +0.0299], better 23, worse 15
- fires not in the training set (14 fire-days, 7 fires; base 0.2150, new 0.2345), fires resampled: +0.0196 [+0.0021, +0.0294], better 9, worse 3; days resampled: +0.0196 [-0.0013, +0.0381], better 9, worse 3

| order (observed area) | mean IoU | new minus this (days resampled) |
|---|---|---|
| new | 0.2131 | |
| base | 0.2010 | +0.0121 [-0.0050, +0.0299], better 23, worse 15 |
| elmfire | 0.1646 | +0.0484 [+0.0254, +0.0743], better 29, worse 12 |
| ring | 0.1572 | +0.0559 [+0.0259, +0.0918], better 26, worse 14 |
| ellipse | 0.1076 | +0.1055 [+0.0633, +0.1528], better 33, worse 9 |

Caveats: feature set picked as best of 9 on used days: expect less than +0.020; about 100 scorable fire-days: interval about +-0.013 or wider; large-fire FEDS archive only; WFIGS containment dates as recorded now.
