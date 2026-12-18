#!/bin/bash
cd /home/elinzi/Coding/ignopticon
for d in 26 27 28 29 30; do uv run --script scripts/h2h_score.py --learned 2026-08-$d\T12:00 > data/h2h/score_1530_$d.log 2>&1; done
touch data/h2h/SCORE_REST.DONE
