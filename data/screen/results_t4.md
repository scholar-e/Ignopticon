## Test 4: feature ablation for the cell order (5-fold OOF by fire over Aug 2-14, development), mean IoU at plainA n

|          |   full |   no toa_min_h, frac_reach |   no ELMFIRE (also toa_adj1_h) |
|:---------|-------:|---------------------------:|-------------------------------:|
| mean IoU |  0.168 |                      0.167 |                          0.167 |

n = 371 fire-days

- no toa_min_h, frac_reach - full: -0.001 [-0.002, +0.000] (better 128, worse 146)
- no ELMFIRE (also toa_adj1_h) - full: -0.001 [-0.002, +0.001] (better 132, worse 146)
