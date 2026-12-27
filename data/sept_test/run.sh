#!/bin/bash
# September test (MODELLING_LOG entry 59): data -> manifest -> sample (committed) -> ensembles -> one-time scoring. Resumable.
# Start: setsid nohup data/sept_test/run.sh >> data/sept_test/run.log 2>&1 &     Markers: data/sept_test/DONE or FAILED.
set -u -o pipefail
cd "$(dirname "$0")/../.."
T=data/sept_test
exec 9> $T/run.lock; flock -n 9 || { echo "already running"; exit 1; }
rm -f $T/FAILED
[ -e $T/DONE ] && { echo "already done"; exit 0; }
export FEDS_SNAP=earth/public/data/fires/feds/2026/09 FEDS_PREV=$T/feds_prev
export MANIFEST=$T/manifest.json TASKS=$T/tasks.txt CATALOG=$T/catalog.csv
say() { echo "$(date -u +%FT%TZ) $*"; }
fail() { say "FAILED: $*" | tee $T/FAILED; exit 1; }
mkdir -p $FEDS_SNAP $FEDS_PREV $T/logs
echo $$ > $T/run.pid

# 1. FEDS snapshots (Aug 31 goes to FEDS_PREV: case history of the Sep 3 issue; nothing is added to the site)
[ -s $FEDS_PREV/31-0000.json ] || cp earth/public/data/fires/feds/2026/08/31-0000.json $FEDS_PREV/
feds_list() { echo "$FEDS_PREV/31-1200.json 2026-08-31T12:00:00"
  for d in $(seq -w 1 30); do for h in 00 12; do echo "$FEDS_SNAP/$d-${h}00.json 2026-09-${d}T$h:00:00"; done; done; }
for try in 1 2; do
  feds_list | xargs -P4 -n2 sh -c '[ -s "$0" ] || uv run --script scripts/feds_to_earth_json.py "$0" "$1" >> data/sept_test/feds.log 2>&1 || echo "feds $1 failed"'
done
feds_list | while read f t; do [ -s $f ] || exit 1; done || fail "FEDS snapshots missing (feds.log)"
python3 - <<'E' || fail "a snapshot is not from the large-fire collection (design differs from late August)"
import glob, json
bad = [p for d in ('earth/public/data/fires/feds/2026/09', 'data/sept_test/feds_prev') for p in glob.glob(d + '/*.json')
       if not json.load(open(p))['source'].startswith('NASA FEDS large fires')]
print('not large-fire:', bad) if bad else None
raise SystemExit(bool(bad))
E
say "FEDS ok"

# 2. gridMET fm100 of the day before each issue
for d in $(seq -w 2 28); do
  f=data/perimeter_batch/gridmet_fm100_202609$d.tif
  [ -s $f ] || uv run --script scripts/gridmet_fm100_tif.py 2026-09-$d $f || uv run --script scripts/gridmet_fm100_tif.py 2026-09-$d $f || fail "fm100 $d"
done
say "fm100 ok"

# 3-4. manifest of all eligible uncontained fire-days, prefilter and one draw
if [ ! -s $T/tasks_sample.txt ]; then
  ISS=$(for d in $(seq -w 3 29); do printf '2026-09-%sT12:00,' $d; done); ISS=${ISS%,}
  if [ ! -s $T/manifest.json ]; then
    FOCUS=0 MULTIDAY_ISSUES=$ISS uv run --script scripts/multiday.py manifest > $T/manifest.log 2>&1 \
      || { rm -f $T/manifest.json; FOCUS=0 MULTIDAY_ISSUES=$ISS uv run --script scripts/multiday.py manifest > $T/manifest.log 2>&1; } \
      || { rm -f $T/manifest.json; fail "manifest (manifest.log)"; }
  fi
  uv run --script scripts/sept_test.py sample || fail "sample"
fi
say "sample: $(tr -d '\n' < $T/sample.json)"

# 5. the sampled list is committed before any run
F="$T/tasks_sample.txt $T/sample.json $T/manifest.json $T/tasks.txt $T/catalog.csv"
git add $F
git diff --cached --quiet -- $F || git commit -q -m "September test: eligible manifest and sampled task list, drawn before any run (entry 59)" -- $F || fail "commit of the sample"
git push -q origin main || say "WARNING: push failed; the sample commit is local"
say "sample committed $(git log -1 --format=%h -- $T/tasks_sample.txt)"

# 6-7. 11-member ensembles, 4 tasks at a time
export TASKS=$T/tasks_sample.txt
# status of task N: done | excluded (by design) | todo
cat > $T/state.py <<'E'
import json, os, sys
_, issue, fire, _ = open('data/sept_test/tasks_sample.txt').read().split('\n')[int(sys.argv[1])].split('\t')
p = f'data/multiday/status/{issue[:10].replace("-", "")}/{fire}.json'
s = json.load(open(p)) if os.path.exists(p) else {}
ok = s.get('status') in ('complete', 'partial')
ex = any(k in s.get('error', '') for k in ('no FEDS start', 'no associated VIIRS hot cells', 'bounding box truncated'))
print('done' if ok else 'excluded' if s.get('status') == 'failed' and ex else 'todo')
E
one() {
  [ "$(python3 data/sept_test/state.py $1)" = todo ] || return 0
  free=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
  if [ $free -lt 25 ]; then echo "$(date -u +%FT%TZ) FAILED: free disk ${free} GB < 25 GB" > data/sept_test/FAILED; return 255; fi
  t0=$(date +%s)
  LANDSCAPE_DEM=landfire WORKERS=4 uv run --script scripts/multiday.py task $1 > data/sept_test/logs/task$1.log 2>&1
  rc=$?; echo "$(date -u +%FT%TZ) task $1 exit $rc $(($(date +%s) - t0))s free ${free}G"
}
export -f one
runall() { xargs -P4 -I{} bash -c 'one {} || exit 255'; }
n=$(grep -c . $TASKS)
say "smoke test: tasks 0-3 of $n"
seq 0 3 | runall; [ -e $T/FAILED ] && exit 1
ok=0; for i in 0 1 2 3; do s=$(python3 $T/state.py $i); say "task $i $s"; [ $s = todo ] && { seq $i $i | runall; [ "$(python3 $T/state.py $i)" = todo ] && fail "smoke task $i failed twice (logs/task$i.log)"; }
  [ "$(python3 $T/state.py $i)" = done ] && ok=1; done
[ $ok = 1 ] || { say "no smoke task completed; trying 4 more"; seq 4 7 | runall; c=0; for i in 4 5 6 7; do [ "$(python3 $T/state.py $i)" = done ] && c=1; done; [ $c = 1 ] || fail "none of the first 8 tasks completed"; }
say "smoke ok; running all"
seq 0 $((n-1)) | runall; [ -e $T/FAILED ] && exit 1
say "retrying unexpected failures once"
seq 0 $((n-1)) | runall; [ -e $T/FAILED ] && exit 1
left=0; for i in $(seq 0 $((n-1))); do [ "$(python3 $T/state.py $i)" = todo ] && left=$((left+1)); done
say "runs finished; $left tasks still failed for other reasons"
[ $left -le $((n/10)) ] || fail "$left of $n tasks failed for unexpected reasons; not scoring (fix, then restart)"

# 8. scoring, once
I=$(cut -f2 $TASKS | sort -u | tr '\n' ' ')
for i in $I; do WHERE_ISSUE=$i uv run --script scripts/where_skill.py manifest >> $T/where.log 2>&1 || fail "where_skill manifest $i"; done
uv run --script scripts/cell_rank.py features $I > $T/features.log 2>&1 || fail "cell_rank features"
uv run --script scripts/sept_test.py feats > $T/feats.log 2>&1 || fail "screen2 features"
uv run --script scripts/sept_test.py score > $T/score.log 2>&1 || fail "score (score.log)"
say "DONE"; touch $T/DONE
