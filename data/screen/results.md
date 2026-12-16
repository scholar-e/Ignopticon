# Screening tests, development days Aug 2-14 2026 (all out-of-fold / development; not a test; Aug 15-30 untouched)

CIs: paired bootstrap 95% by fire-day (persist_size.boot, 10000 resamples). Script: scripts/screen.py (t1..t4).

## Test 1: area blends (out of fold, development days; same arms/folds as entry 47, reproduces rows_cv.csv)

geo = sqrt(persist n x learnedArea n); persistFB = persist where a recent rate exists, else learnedArea n (instead of n_plain). Fire-days with a recent rate: 357 of 371.

### Aug 2-11 (n = 338)

|             |   mean_IoU |   pooled_IoU |   area_ratio_pooled |
|:------------|-----------:|-------------:|--------------------:|
| plainA      |      0.169 |        0.163 |               1.795 |
| learnedArea |      0.183 |        0.154 |               0.584 |
| persist     |      0.189 |        0.191 |               2.167 |
| geo         |      0.199 |        0.194 |               1.075 |
| persistFB   |      0.189 |        0.193 |               2.141 |

- mean IoU geo - plainA: +0.030 [+0.019, +0.041] (better 198, worse 129)
- mean IoU geo - persist: +0.010 [+0.004, +0.016] (better 193, worse 127)
- mean IoU persistFB - plainA: +0.020 [+0.010, +0.031] (better 181, worse 148)
- mean IoU persistFB - persist: +0.000 [-0.001, +0.001] (better 7, worse 6)

### Aug 12-14 (n = 33)

|             |   mean_IoU |   pooled_IoU |   area_ratio_pooled |
|:------------|-----------:|-------------:|--------------------:|
| plainA      |      0.153 |        0.162 |               2.888 |
| learnedArea |      0.168 |        0.172 |               0.85  |
| persist     |      0.173 |        0.164 |               2.884 |
| geo         |      0.183 |        0.184 |               1.521 |
| persistFB   |      0.172 |        0.162 |               2.825 |

- mean IoU geo - plainA: +0.030 [+0.011, +0.051] (better 21, worse 11)
- mean IoU geo - persist: +0.009 [-0.008, +0.027] (better 20, worse 11)
- mean IoU persistFB - plainA: +0.019 [+0.001, +0.038] (better 21, worse 11)
- mean IoU persistFB - persist: -0.001 [-0.004, +0.000] (better 0, worse 1)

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

## Test 4: feature ablation for the cell order (5-fold OOF by fire over Aug 2-14, development), mean IoU at plainA n

|          |   full |   no toa_min_h, frac_reach |   no ELMFIRE (also toa_adj1_h) |
|:---------|-------:|---------------------------:|-------------------------------:|
| mean IoU |  0.168 |                      0.167 |                          0.167 |

n = 371 fire-days

- no toa_min_h, frac_reach - full: -0.001 [-0.002, +0.000] (better 128, worse 146)
- no ELMFIRE (also toa_adj1_h) - full: -0.001 [-0.002, +0.001] (better 132, worse 146)

Note t1: re-running the OOF pipeline gave learnedArea n differing from area_learn rows_cv.csv on 70 of 371 fire-days (plainA hits on 2, persist hits on 2; LightGBM run-to-run differences), but the arm means match entry 47 (0.183 / 0.189 / 0.169).
