#!/bin/bash
# Aug 15-30 12Z fresh days (entries 47+): FEDS snapshots -> fm100 -> frozen manifest -> 11-member ensembles, local.
set -u
cd /home/elinzi/Coding/ignopticon
for d in $(seq 16 31); do for h in 0000 1200; do
  f=earth/public/data/fires/feds/2026/08/$d-$h.json
  [ -s $f ] && continue; [ $d = 31 ] && [ $h = 1200 ] && continue
  uv run --script scripts/feds_to_earth_json.py $f 2026-08-${d}T${h:0:2}:00:00 >> data/multiday/feds_1530.log 2>&1 || echo "feds $d $h failed" >> data/multiday/feds_1530.log
done; done
for d in $(seq 14 29); do
  f=data/perimeter_batch/gridmet_fm100_202608$d.tif; [ -s $f ] || uv run --script scripts/gridmet_fm100_tif.py 2026-08-$d $f
done
ISS=$(for d in $(seq 15 30); do printf '2026-08-%02dT12:00,' $d; done); ISS=${ISS%,}
export MANIFEST=data/multiday/manifest_1530.json TASKS=data/multiday/tasks_1530.txt CATALOG=data/multiday/catalog_1530.csv
[ -s $TASKS ] || FOCUS=0 MULTIDAY_ISSUES=$ISS uv run --script scripts/multiday.py manifest > data/multiday/manifest_1530.log 2>&1
n=$(wc -l < $TASKS); mkdir -p data/multiday/logs_1530
seq 0 $((n-1)) | xargs -P4 -I{} sh -c 'env LANDSCAPE_DEM=landfire WORKERS=4 uv run --script scripts/multiday.py task {} > data/multiday/logs_1530/task{}.log 2>&1; echo "task {} exit $?"' > data/multiday/logs_1530/progress.log 2>&1
touch data/multiday/RUN1530.DONE
