# Learned area, out of fold (cell scores and area model, 5 folds by fire id; in-sample days, OOF only)

Area-model log-RMSE OOF: {'abs': 1.396056640726579, 'ratio': 1.3978170969303545}; target chosen: abs. Configurations tried: 2 (abs, ratio), ridge alpha 1.0 fixed.

## Aug 2-11 (n = 338 fire-days)

All arms use the learned cell order; n = cells taken. plainA n = adj1 12 h reach; persist = entry-39 alpha x recent rate x 12 h (fallback n_plain); oracle n = observed growth. Area ratio = n / observed growth.

|             |   mean_IoU |   pooled_IoU |   area_ratio_pooled |   area_ratio_median |
|:------------|-----------:|-------------:|--------------------:|--------------------:|
| plainA      |      0.169 |        0.163 |               1.795 |               3.193 |
| learnedArea |      0.183 |        0.154 |               0.584 |               0.837 |
| persist     |      0.189 |        0.191 |               2.167 |               2.251 |
| oracle      |      0.236 |        0.241 |               1     |               1     |

- mean IoU learnedArea - plainA: +0.014 [+0.002, +0.026], better 162, worse 166 (n = 338)
- mean IoU persist - plainA: +0.020 [+0.010, +0.030], better 174, worse 142 (n = 338)
- mean IoU learnedArea - persist: -0.006 [-0.016, +0.005], better 149, worse 174 (n = 338)

## Aug 12-14 (n = 33 fire-days)

All arms use the learned cell order; n = cells taken. plainA n = adj1 12 h reach; persist = entry-39 alpha x recent rate x 12 h (fallback n_plain); oracle n = observed growth. Area ratio = n / observed growth.

|             |   mean_IoU |   pooled_IoU |   area_ratio_pooled |   area_ratio_median |
|:------------|-----------:|-------------:|--------------------:|--------------------:|
| plainA      |      0.153 |        0.162 |               2.888 |               3.424 |
| learnedArea |      0.167 |        0.172 |               0.85  |               1.159 |
| persist     |      0.173 |        0.164 |               2.884 |               2.935 |
| oracle      |      0.198 |        0.219 |               1     |               1     |

- mean IoU learnedArea - plainA: +0.015 [-0.015, +0.045], better 18, worse 14 (n = 33)
- mean IoU persist - plainA: +0.021 [+0.002, +0.039], better 21, worse 10 (n = 33)
- mean IoU learnedArea - persist: -0.006 [-0.036, +0.024], better 16, worse 15 (n = 33)

