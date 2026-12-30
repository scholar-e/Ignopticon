# The current model on 2018-2021 fires (entry 63): 139 of 160 sampled fire-days scored, 104 fires

Models trained on August 2026 only. Intervals resample fires. Scored once.

| not scored because | fire-days |
|---|---|
| run failed: ValueError('no associated VIIRS hot cells in 6 h before issue') | 18 |
| run failed: <HTTPError 404: 'Not Found'> | 1 |
| run failed: URLError(gaierror(-2, 'Name or service not known')) | 1 |
| no observed burnable growth in domain at +12 h | 1 |

## Location: mean overlap (IoU) at the observed growth area

| forecast | mean IoU | ours minus this |
|---|---|---|
| ours | 0.227 | |
| elmfire | 0.182 | +0.045 [+0.029, +0.061], better 96, worse 38 |
| ring | 0.172 | +0.055 [+0.035, +0.074], better 92, worse 39 |
| ellipse | 0.131 | +0.096 [+0.074, +0.117], better 110, worse 26 |

## The whole forecast, with the area it would really have used

- ours 0.177, ELMFIRE as it is 0.131: +0.046 [+0.028, +0.063], better 102, worse 36
- median forecast area / observed: ours 1.19, ELMFIRE 4.06

## Tight worst case

- share of all growth inside 0.904, mean per fire-day 0.857, fire-days with at least 80% inside 0.791

## By year

| year | fire-days | ours | elmfire | ring | ellipse | ours - elmfire | whole forecast | growth in worst case |
|---|---|---|---|---|---|---|---|---|
| 2018 | 35 | 0.216 | 0.186 | 0.163 | 0.128 | +0.030 [+0.002, +0.054], better 26, worse 9 | 0.176 | 0.904 |
| 2019 | 33 | 0.230 | 0.175 | 0.161 | 0.104 | +0.055 [+0.016, +0.089], better 23, worse 7 | 0.156 | 0.795 |
| 2020 | 35 | 0.258 | 0.193 | 0.181 | 0.152 | +0.065 [+0.030, +0.101], better 26, worse 9 | 0.198 | 0.943 |
| 2021 | 36 | 0.206 | 0.173 | 0.182 | 0.138 | +0.033 [+0.004, +0.061], better 21, worse 13 | 0.176 | 0.885 |

Caveats: LANDFIRE LF2016 fuels, so no fire sees its own scar, but burns since 2017 are missing; two VIIRS satellites instead of three; FEDS archive outlines, not the near-real-time ones; WFIGS containment dates as recorded now.
