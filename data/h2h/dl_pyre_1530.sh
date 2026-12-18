#!/bin/bash
cd /home/elinzi/Coding/ignopticon
for d in 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30; do DAY=202608$d bash data/h2h/dl_pyre.sh; done
touch data/h2h/PYRE_1530.DONE
