#!/bin/bash
# One-time scoring of the frozen rules (entries 47-50) on Aug 15-30. Order pinned 2026-12-16, before any result was read.
set -e; cd "$(dirname "$0")/../.."
I=$(for d in $(seq 15 30); do echo -n "2026-08-${d}T12:00 "; done)
for i in $I; do WHERE_ISSUE=$i uv run --script scripts/where_skill.py manifest; done   # uncontained fire-day sets, same procedure as Aug 3-11
uv run --script scripts/cell_rank.py features $I
uv run --script scripts/area_learn.py test $I            # entry 47 learnedArea + entry 48 geo blend
uv run --script scripts/cell_rank.py daily $I            # entry 49
uv run --script scripts/cell_rank.py test-daily $I
uv run --script scripts/worstcase_v2.py test $I          # entry 50
touch data/multiday/SCORE1530.DONE
