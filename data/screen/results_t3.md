## Test 3: leave-one-day-out for the cell order, mean IoU at plainA n (Aug 3-14 held-out days, development; Aug 2 has no earlier day)

allOther_exFire = train on every other dev day, minus fires present on the held-out day; before_exFire = train only on earlier days, same fire exclusion; before_sameFire = earlier days, same fires allowed (what a real deployment has).

|          |   allOther_exFire |   before_exFire |   before_sameFire |
|:---------|------------------:|----------------:|------------------:|
| mean IoU |             0.159 |           0.153 |             0.169 |

n = 341 fire-days

- allOther_exFire - before_exFire: +0.006 [+0.002, +0.011] (better 139, worse 118)
- allOther_exFire - before_sameFire: -0.011 [-0.015, -0.006] (better 116, worse 153)
- before_sameFire - before_exFire: +0.017 [+0.012, +0.022] (better 163, worse 108)
- Aug 3-7 (n=168) allOther_exFire - before_exFire: +0.014 [+0.006, +0.022] (better 79, worse 60)
- Aug 8-14 (n=173) allOther_exFire - before_exFire: -0.001 [-0.003, +0.002] (better 60, worse 58)
