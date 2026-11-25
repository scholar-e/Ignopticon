# Learned cell order, Aug 8-11 (scored once, model frozen 2026-11-25T10:53:49+00:00), n = 140 fire-days

cur = earliest ensemble arrival then distance (entry 35 order); lrn = learned score inside the domain. plainA = area of the adj1 12 h reach; oracleA = observed growth area (truth, ceiling); wcA = entry-35 worst-case area (graded on capture; ge80 = share of fire-days >= 80%). plain adj1 as run: mean IoU 0.127.

|                        |     all |   big (top 10% growth) |   surprise (top 10% growth / G) |    rest |
|:-----------------------|--------:|-----------------------:|--------------------------------:|--------:|
| n                      | 140     |                 14     |                          14     | 126     |
| obs_km2                | 955.6   |                554.1   |                         305.9   | 401.4   |
| plainA cur mean IoU    |   0.125 |                  0.147 |                           0.19  |   0.123 |
| plainA cur pooled IoU  |   0.128 |                  0.138 |                           0.135 |   0.122 |
| plainA lrn mean IoU    |   0.153 |                  0.158 |                           0.217 |   0.153 |
| plainA lrn pooled IoU  |   0.153 |                  0.145 |                           0.148 |   0.158 |
| oracleA cur mean IoU   |   0.189 |                  0.164 |                           0.262 |   0.192 |
| oracleA cur pooled IoU |   0.2   |                  0.183 |                           0.201 |   0.222 |
| oracleA lrn mean IoU   |   0.214 |                  0.213 |                           0.294 |   0.214 |
| oracleA lrn pooled IoU |   0.234 |                  0.213 |                           0.241 |   0.262 |
| wc cur capture         |   0.799 |                  0.697 |                           0.611 |   0.934 |
| wc cur ge80            |   0.9   |                  0.5   |                           0.357 |   0.944 |
| wc lrn capture         |   0.822 |                  0.72  |                           0.598 |   0.958 |
| wc lrn ge80            |   0.914 |                  0.571 |                           0.5   |   0.952 |

- plainA mean IoU lrn - cur: +0.028 [+0.019, +0.038], better 101, worse 25
- oracleA mean IoU lrn - cur: +0.025 [+0.008, +0.042], better 80, worse 43
- wcA capture per fire-day lrn - cur: +0.006 [-0.012, +0.022], better 25, worse 12
- wcA capture big: +0.034 [-0.044, +0.102], better 9, worse 4
- wcA capture surprise: +0.019 [-0.050, +0.076], better 10, worse 4
