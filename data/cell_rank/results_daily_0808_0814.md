# Frozen model.txt vs daily-retrained model, n = 173 fire-days, issues 2026-08-08..2026-08-14, IoU at plainA n

- current order (entry 35) mean IoU 0.127
- frozen model.txt: mean 0.152, pooled 0.153
- daily model: mean 0.154, pooled 0.155
- mean IoU daily - frozen: +0.002 [-0.000, +0.005], better 58, worse 47
- pooled IoU daily - frozen: +0.002 [-0.002, +0.007]
