# Will it grow in 12 h? 2018-2021, leave one year out (development)

Trees, separate models for the two groups; intervals resample fires.

## Stop: fires with fresh heat at the issue

6704 fire-days, 788 fires, 75.3% grew

| score | AUC | minus recent rate | quiet days flagged when 90% of growing ones are |
|---|---|---|---|
| recent rate | 0.759 [+0.734, +0.780] |  | 0.556 |
| history | 0.782 [+0.760, +0.801] | +0.023 [+0.011, +0.035] | 0.547 |
| history + heat | 0.823 [+0.805, +0.839] | +0.064 [+0.052, +0.079] | 0.466 |
| + weather of the day before | 0.825 [+0.806, +0.840] | +0.066 [+0.054, +0.080] | 0.483 |
| + weather of the day itself | 0.852 [+0.836, +0.866] | +0.093 [+0.079, +0.109] | 0.431 |

- history + heat minus history: +0.0415 [+0.0331, +0.0512]
- + weather of the day before minus history + heat: +0.0014 [-0.0019, +0.0047]
- + weather of the day itself minus + weather of the day before: +0.0273 [+0.0206, +0.0345]

| year | fire-days | recent rate | history | history + heat | + weather of the day before | + weather of the day itself |
|---|---|---|---|---|---|---|
| 2018 | 1810 | 0.768 | 0.796 | 0.845 | 0.841 | 0.864 |
| 2019 | 661 | 0.655 | 0.742 | 0.791 | 0.793 | 0.812 |
| 2020 | 1901 | 0.782 | 0.788 | 0.833 | 0.832 | 0.856 |
| 2021 | 2332 | 0.758 | 0.777 | 0.805 | 0.810 | 0.849 |

## Wake-up: no fresh heat, heat within 5 days

6311 fire-days, 869 fires, 14.1% grew

| score | AUC | minus recent rate | quiet days flagged when 90% of growing ones are |
|---|---|---|---|
| recent rate | 0.716 [+0.697, +0.734] |  | 1.000 |
| history | 0.796 [+0.779, +0.814] | +0.081 [+0.066, +0.096] | 0.529 |
| history + heat | 0.803 [+0.786, +0.821] | +0.088 [+0.073, +0.104] | 0.505 |
| + weather of the day before | 0.813 [+0.797, +0.830] | +0.098 [+0.083, +0.112] | 0.464 |
| + weather of the day itself | 0.840 [+0.826, +0.856] | +0.125 [+0.110, +0.140] | 0.433 |

- history + heat minus history: +0.0072 [+0.0004, +0.0142]
- + weather of the day before minus history + heat: +0.0100 [+0.0027, +0.0168]
- + weather of the day itself minus + weather of the day before: +0.0271 [+0.0196, +0.0349]

| year | fire-days | recent rate | history | history + heat | + weather of the day before | + weather of the day itself |
|---|---|---|---|---|---|---|
| 2018 | 1784 | 0.735 | 0.805 | 0.821 | 0.818 | 0.844 |
| 2019 | 1031 | 0.716 | 0.813 | 0.818 | 0.832 | 0.862 |
| 2020 | 1808 | 0.716 | 0.820 | 0.831 | 0.851 | 0.871 |
| 2021 | 1688 | 0.690 | 0.757 | 0.755 | 0.778 | 0.815 |

## On the simulated fire-days of entries 64 and 66, weighted as there

232 of 255 matched.

| score | AUC | minus our forecast area |
|---|---|---|
| our forecast area | 0.748 | +0.000 [+0.000, +0.000] |
| history + heat | 0.799 | +0.051 [+0.005, +0.100] |
| + weather of the day before | 0.795 | +0.047 [-0.000, +0.098] |
