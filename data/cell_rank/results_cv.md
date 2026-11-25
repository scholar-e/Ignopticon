# Learned cell order, Aug 2-7 out-of-fold (5 folds by fire; in-sample days), n = 198 fire-days

cur = earliest ensemble arrival then distance (entry 35 order); lrn = learned score inside the domain. plainA = area of the adj1 12 h reach; oracleA = observed growth area (truth, ceiling); wcA = entry-35 worst-case area (graded on capture; ge80 = share of fire-days >= 80%). plain adj1 as run: mean IoU 0.152.

|                        |      all |   big (top 10% growth) |   surprise (top 10% growth / G) |    rest |
|:-----------------------|---------:|-----------------------:|--------------------------------:|--------:|
| n                      |  198     |                 20     |                          20     | 178     |
| obs_km2                | 1864.6   |               1210     |                         644.1   | 654.7   |
| plainA cur mean IoU    |    0.15  |                  0.125 |                           0.183 |   0.153 |
| plainA cur pooled IoU  |    0.134 |                  0.118 |                           0.11  |   0.146 |
| plainA lrn mean IoU    |    0.18  |                  0.179 |                           0.217 |   0.18  |
| plainA lrn pooled IoU  |    0.174 |                  0.18  |                           0.181 |   0.171 |
| oracleA cur mean IoU   |    0.205 |                  0.158 |                           0.27  |   0.21  |
| oracleA cur pooled IoU |    0.195 |                  0.184 |                           0.214 |   0.211 |
| oracleA lrn mean IoU   |    0.253 |                  0.262 |                           0.318 |   0.252 |
| oracleA lrn pooled IoU |    0.259 |                  0.26  |                           0.279 |   0.258 |
| wc cur capture         |    0.843 |                  0.783 |                           0.738 |   0.924 |
| wc cur ge80            |    0.864 |                  0.55  |                           0.35  |   0.899 |
| wc lrn capture         |    0.884 |                  0.833 |                           0.767 |   0.953 |
| wc lrn ge80            |    0.919 |                  0.8   |                           0.4   |   0.933 |

- plainA mean IoU lrn - cur: +0.029 [+0.020, +0.039], better 149, worse 33
- oracleA mean IoU lrn - cur: +0.048 [+0.032, +0.064], better 129, worse 57
- wcA capture per fire-day lrn - cur: +0.025 [+0.014, +0.036], better 55, worse 22
- wcA capture big: +0.084 [+0.032, +0.140], better 15, worse 4
- wcA capture surprise: +0.020 [-0.025, +0.064], better 11, worse 9
