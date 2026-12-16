## Test 2: worst-case floor A'' = max(A', most-likely n) (Aug 2-14, development; current cell order, as worstcase_tail)

A' = max(A_entry35, k x rate x 12 h), k = 6.50. floorPlain: most-likely n = n_plain (adj1 reach, the demo's most-likely area); floorPersist: n = persist n. Capture = hits / observed growth cells. n = 371 fire-days; A' < n_plain on 18.

| group                |   n |   wcp capture pooled |   wcp ge80 |   wcp area/obs |   floorPlain capture pooled |   floorPlain ge80 |   floorPlain area/obs |   floorPersist capture pooled |   floorPersist ge80 |   floorPersist area/obs |
|:---------------------|----:|---------------------:|-----------:|---------------:|----------------------------:|------------------:|----------------------:|------------------------------:|--------------------:|------------------------:|
| all                  | 371 |                0.857 |      0.898 |         20.591 |                       0.863 |             0.898 |                20.656 |                         0.858 |               0.898 |                  20.622 |
| big (top 10% growth) |  38 |                0.816 |      0.711 |          8.18  |                       0.823 |             0.711 |                 8.259 |                         0.817 |               0.711 |                   8.227 |
| rest                 | 333 |                0.923 |      0.919 |         40.48  |                       0.925 |             0.919 |                40.524 |                         0.924 |               0.919 |                  40.486 |

- capture per fire-day floorPlain - A': +0.003 [+0.001, +0.006] (better 11, worse 0)
- area per fire-day (n / observed) floorPlain - A': +2.734 [+0.062, +7.909] (better 18, worse 0)
- capture per fire-day floorPersist - A': +0.001 [+0.000, +0.004] (better 3, worse 0)
- area per fire-day (n / observed) floorPersist - A': +0.015 [+0.000, +0.037] (better 3, worse 0)
