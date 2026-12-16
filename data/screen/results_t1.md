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
