# Entry 51: adj1 control only vs the 11-member ensemble (development, Aug 2-14, uncontained fire-days; paired bootstrap 95% by fire-day)

## Part 1: most-likely forecast (5-fold OOF by fire, learned order, Aug 2-14, development)

n = 371 fire-days. Mean domain cells: ensemble 175270, adj1 174992; fire-days with observed growth outside the domain: ensemble 44, adj1 37. Self-check vs screen rows_t1.csv (nondeterminism): plainA hits differ on 4 of 371.

|                  |   mean_IoU |   pooled_IoU |   area_ratio_pooled |
|:-----------------|-----------:|-------------:|--------------------:|
| plainA ensemble  |      0.168 |        0.163 |               1.832 |
| plainA adj1 only |      0.168 |        0.163 |               1.832 |
| geo ensemble     |      0.198 |        0.194 |               1.089 |
| geo adj1 only    |      0.199 |        0.192 |               1.088 |

- plainA, adj1 only - ensemble: mean IoU -0.000 [-0.001, +0.001] (better 152, worse 129); pooled IoU +0.000 [-0.003, +0.003]
- geo, adj1 only - ensemble: mean IoU +0.001 [-0.001, +0.002] (better 176, worse 171); pooled IoU -0.002 [-0.005, +0.001]

## Part 2: worst case at the same area (Aug 2-14, development; orders out of fold)

n = 371 fire-days; big = top 10% by observed growth (38), surprise = top 10% by growth / size law (38). cur = earliest arrival then distance (ensemble: over members; adj1: control only); lrn = learned order (adj1 lrn: cell model without the two ensemble features, adj1 domain). Area rows are identical across orders (same n).

### A' (current worst case; baseline ensemble cur)

| order        |   pooled |   mean_fd |   ge80 |   big |   surprise |   area_pooled |
|:-------------|---------:|----------:|-------:|------:|-----------:|--------------:|
| ensemble cur |    0.857 |     0.947 |  0.898 | 0.816 |      0.74  |        20.591 |
| ensemble lrn |    0.876 |     0.961 |  0.93  | 0.833 |      0.749 |        20.591 |
| adj1 cur     |    0.857 |     0.951 |  0.903 | 0.815 |      0.737 |        20.589 |
| adj1 lrn     |    0.877 |     0.961 |  0.927 | 0.836 |      0.75  |        20.589 |

- ensemble lrn - ensemble cur: pooled capture +0.019 [+0.000, +0.041]; mean per fire-day +0.014 [+0.008, +0.021]; big +0.018 [-0.011, +0.053]; surprise +0.010 [-0.024, +0.053]
- adj1 cur - ensemble cur: pooled capture +0.001 [-0.004, +0.005]; mean per fire-day +0.005 [+0.002, +0.009]; big -0.001 [-0.007, +0.006]; surprise -0.002 [-0.010, +0.006]
- adj1 lrn - ensemble cur: pooled capture +0.020 [+0.002, +0.041]; mean per fire-day +0.016 [+0.009, +0.023]; big +0.020 [-0.008, +0.054]; surprise +0.010 [-0.024, +0.051]

### entry-50 rule n = 8.83790055252664 x n_geo (baseline ensemble lrn)

| order        |   pooled |   mean_fd |   ge80 |   big |   surprise |   area_pooled |
|:-------------|---------:|----------:|-------:|------:|-----------:|--------------:|
| ensemble cur |    0.795 |     0.806 |  0.666 | 0.78  |      0.774 |         9.628 |
| ensemble lrn |    0.857 |     0.883 |  0.817 | 0.828 |      0.785 |         9.628 |
| adj1 cur     |    0.79  |     0.819 |  0.685 | 0.772 |      0.763 |         9.627 |
| adj1 lrn     |    0.857 |     0.881 |  0.811 | 0.829 |      0.784 |         9.627 |

- ensemble cur - ensemble lrn: pooled capture -0.062 [-0.095, -0.034]; mean per fire-day -0.077 [-0.096, -0.059]; big -0.048 [-0.100, -0.008]; surprise -0.011 [-0.060, +0.026]
- adj1 cur - ensemble lrn: pooled capture -0.066 [-0.098, -0.040]; mean per fire-day -0.063 [-0.079, -0.046]; big -0.056 [-0.106, -0.020]; surprise -0.022 [-0.069, +0.009]
- adj1 lrn - ensemble lrn: pooled capture +0.000 [-0.003, +0.003]; mean per fire-day -0.001 [-0.007, +0.004]; big +0.001 [-0.003, +0.005]; surprise -0.001 [-0.006, +0.006]

Secondary, adj1 lrn with its own n_geo (c = 8.83790055252664): pooled capture 0.855 at area 9.6x (ensemble lrn 0.857 at 9.6x); pooled capture diff -0.002 [-0.005, +0.002], area diff -0.008 [-0.177, +0.203].
