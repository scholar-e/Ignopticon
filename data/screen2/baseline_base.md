# Basic predictions vs ours, Aug 2-30: which ground burns, everyone marking the same area (n = 714; learned = out of fold "base")

| prediction | mean IoU | learned minus this (days resampled; better/worse) |
|---|---|---|
| even ring around the fire | 0.164 | +0.057 [+0.049, +0.065] 469/193 |
| wind ellipse (basic) | 0.138 | +0.083 [+0.074, +0.093] 512/150 |
| ELMFIRE ensemble order | 0.181 | +0.040 [+0.033, +0.046] 462/191 |
| learned order | 0.221 |  |
