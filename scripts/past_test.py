#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Accuracy of the current frozen model on past fires: 2018-2021, seasons it never saw (MODELLING_LOG entry 63).

  sample   40 random fire-days per year from data/past_weather/rows.csv -> data/past_test/{tasks.txt,catalog.csv,plan.json,feds/}
  run [N]  multiday.py task for each (first N per year), one worker per year; raw downloads are deleted as it goes. Resumable
  score    once: cell features, then the frozen models -> data/past_test/{results.md,rows.csv}
  check    self-checks"""
import csv, datetime as dt, glob, hashlib, json, logging, os, shutil, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; os.chdir(ROOT)
OUT = Path('data/past_test')
FEDS = 'https://openveda.cloud/api/features/collections/public.eis_fire_lf_perimeter_archive/items?'
YEARS, PER_YEAR, SEED = ('2018', '2019', '2020', '2021'), 40, 0
FIRST = '2018-07-13'      # the first 12Z HRRR run with 24 h of forecast
MIN_FREE_GB = 15
BY_DESIGN = ('no FEDS start', 'no associated VIIRS hot cells', 'bounding box truncated')
FROZEN = ['data/sept_test/model_base.txt', 'data/cell_rank/model.txt', 'data/area_learn/model.json', 'data/area_learn/rule.json',
          'data/persist_size/rule.json', 'data/worstcase_v2/rule.json']
PLAN = dict(
    population=f'12Z fire-days {FIRST[:4]}-2021 (May-Nov, from {FIRST}) of data/past_weather/rows.csv: FEDS large fire, uncontained WFIGS incident, '
               'an outline 18-72 h earlier, and growth > 0.01 km2 at +12 h (without growth the overlap score is undefined)',
    sample=f'{PER_YEAR} fire-days per year, numpy default_rng({SEED}), drawn once, no top-up',
    primary='mean growth IoU at the observed growth area: frozen base cell order minus ELMFIRE order, 95% interval resampling fires',
    secondary=['even ring, wind ellipse', 'IoU at the area actually forecast (geo rule) vs ELMFIRE as it is', 'share of growth inside the tight worst case',
               'each year'],
    decision='none: this measures the current model, nothing is tuned or adopted from it',
    caveats=['LANDFIRE LF2016 fuels, so no fire sees its own scar, but burns since 2017 are missing', 'two VIIRS satellites instead of three',
             'FEDS archive outlines, not the near-real-time ones', 'WFIGS containment dates as recorded now'])
log = logging.getLogger('past_test')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tasks():
    return [l.split('\t') for l in (OUT / 'tasks.txt').read_text().split('\n') if l]


def outlines(row):
    """FEDS outlines of the fire from 3 days before to 3 days after the issue day (what build_fire_case reads), oldest first."""
    from shapely.geometry import shape
    d = dt.date.fromisoformat(row['day']); q = dict(fireid=row['fire'].split('-')[1], limit=200,
                                                    datetime=f'{d - dt.timedelta(3)}T00:00:00Z/{d + dt.timedelta(3)}T23:59:59Z')
    for k in range(4):
        try:
            with urllib.request.urlopen(FEDS + urllib.parse.urlencode(q), timeout=90) as r:
                f = json.load(r)
            break
        except OSError:
            if k == 3:
                raise
    assert f['numberMatched'] == len(f['features']) > 0, row
    return sorted(((x['properties']['t'][:19], x['properties']['farea'], shape(x['geometry']).simplify(.001)) for x in f['features']),
                  key=lambda x: x[:2])   # .001 deg: as feds_to_earth_json.py


def cmd_sample():
    import numpy as np
    if (OUT / 'tasks.txt').exists():
        sys.exit('tasks.txt exists: the sample is drawn once')
    rows = [r for r in csv.DictReader(open('data/past_weather/rows.csv')) if r['year'] in YEARS and r['day'] >= FIRST]
    rng, pick, size = np.random.default_rng(SEED), [], {}
    for y in YEARS:
        q = [r for r in rows if r['year'] == y]; size[y] = len(q)
        pick += [q[i] for i in rng.choice(len(q), PER_YEAR, replace=False)]
    pick.sort(key=lambda r: (r['day'], r['fire']))
    with ThreadPoolExecutor(8) as p:
        P = list(p.map(outlines, pick))
    cont = write_cases(OUT, pick, P)
    for tag, f in cont.items():
        Path(f'data/multiday/containment_{tag}.json').write_text(json.dumps(dict(source='WFIGS via scripts/past_weather.py', fires=f)))
    (OUT / 'plan.json').write_text(json.dumps(dict(drawn=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), population_size=size,
                                                   frozen={p: sha(p) for p in FROZEN}, **PLAN), indent=1) + '\n')
    log.info('%d fire-days of %d fires on %d days, population %s', len(pick), len({r['fire'] for r in pick}), len(cont), size)


def write_cases(OUT, pick, P):
    """tasks.txt, catalog.csv and feds/DAY/ snapshots of the picked fire-days (year, day, fire) -> {day: {feds id: containment}}."""
    from shapely.geometry import mapping
    OUT.mkdir(exist_ok=True); snaps, cont, cat, lines = {}, {}, [], []
    for r, per in zip(pick, P):
        d = dt.date.fromisoformat(r['day']); tag = d.strftime('%Y%m%d'); issue = f'{d}T12:00'
        feds = str(int(r['year']) * 1000000 + int(r['fire'].split('-F')[1])); fire = f'map{tag}-{feds}'   # unique across years
        w, s, e, n = [o for o in per if o[0] <= issue + ':00'][-1][2].bounds
        cat.append(dict(id=fire, west=round(w, 4), south=round(s, 4), east=round(e, 4), north=round(n, 4), start=d - dt.timedelta(1),
                        end=d + dt.timedelta(1), feds_id=feds))
        lines.append(f'new\t{issue}\t{fire}\t{feds}')
        cont.setdefault(tag, {})[feds] = dict(status='uncontained')
        for t, a, g in per:
            snaps.setdefault((tag, t), []).append(dict(type='Feature', geometry=mapping(g), properties=dict(id=int(feds), area_km2=a)))
    for (tag, t), f in snaps.items():
        p = OUT / 'feds' / tag; p.mkdir(parents=True, exist_ok=True)
        (p / f'{t[:10]}-{t[11:13]}00.json').write_text(json.dumps(dict(time=t, features=f)))
    with open(OUT / 'catalog.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, cat[0]); w.writeheader(); w.writerows(cat)
    (OUT / 'tasks.txt').write_text('\n'.join(lines) + '\n')
    return cont


def state(issue, fire):
    try:
        s = json.loads(Path(f'data/multiday/status/{issue[:10].replace("-", "")}/{fire}.json').read_text())
    except (OSError, ValueError):
        return 'todo'
    if s['status'] in ('complete', 'partial'):
        return 'done'
    return 'excluded' if any(k in s.get('error', '') for k in BY_DESIGN) else 'todo'


def raw_files(year):
    """this year's downloads: HRRR runs and VIIRS granules (named by day of year) -> {path: date}."""
    out = {}
    for d in ('hrrr_hourly', 'hrrr_subh'):
        for p in glob.glob(f'data/raw/{d}/hrrr_{year}*'):
            out[p] = dt.datetime.strptime(Path(p).name.split('_')[1], '%Y%m%d').date()
    for p in glob.glob(f'data/training/raw/viirs_fire/*.A{year}*'):
        out[p] = dt.datetime.strptime(Path(p).name.split('.')[1], 'A%Y%j').date()
    return out


def run_year(year, jobs, keep):
    for k, (i, issue, fire, _) in enumerate(jobs):
        if state(issue, fire) != 'todo':
            continue
        free = shutil.disk_usage('/').free / 1e9
        if free < MIN_FREE_GB:
            log.error('%s stopped: %.0f GB free', year, free); return
        d = dt.date.fromisoformat(issue[:10]); fm = f'data/perimeter_batch/gridmet_fm100_{d - dt.timedelta(1):%Y%m%d}.tif'
        with open(OUT / f'logs/{fire}.log', 'a') as f:
            go = lambda *c, **env: subprocess.run(['uv', 'run', '--script', *c], stdout=f, stderr=f, env=dict(os.environ, **env)).returncode
            if not Path(fm).exists():
                go('scripts/gridmet_fm100_tif.py', str(d - dt.timedelta(1)), fm)
            go('scripts/multiday.py', 'task', str(i), FEDS_SNAP=str(OUT / 'feds' / d.strftime('%Y%m%d')), TASKS=str(OUT / 'tasks.txt'),
               CATALOG=str(OUT / 'catalog.csv'), LANDFIRE_YEAR='2016', LANDSCAPE_DEM='landfire', LANDSCAPE_TILE='1024', WORKERS='4')
        s = state(issue, fire); log.info('%s %s (%d of %d in %s), %.0f GB free', fire, s, k + 1, len(jobs), year, free)
        # this worker owns the year and goes by date: nothing before the next window is needed again
        nxt = dt.date.fromisoformat(jobs[k + 1][1][:10]) if k + 1 < len(jobs) else dt.date.max
        for p, t in raw_files(year).items():
            if p not in keep and t < (nxt if 'hrrr_' in p else nxt - dt.timedelta(2)):
                os.remove(p)


def cmd_run(first=PER_YEAR):
    (OUT / 'logs').mkdir(exist_ok=True); T = [(i, *t[1:]) for i, t in enumerate(tasks())]
    f = OUT / 'raw_before.json'   # files that were there before this test are never deleted
    if not f.exists():
        f.write_text(json.dumps([p for y in YEARS for p in raw_files(y)]))
    keep = set(json.loads(f.read_text()))
    for _ in range(2):   # the second pass retries unexpected failures once
        with ThreadPoolExecutor(len(YEARS)) as p:
            list(p.map(lambda y: run_year(y, [t for t in T if t[1][:4] == y][:int(first)], keep), YEARS))
    n = [state(t[1], t[2]) for t in T]; log.info('RUN FINISHED %s', {s: n.count(s) for s in set(n)})


def cmd_score():
    import lightgbm as lgb, numpy as np, pandas as pd
    if (OUT / 'results.md').exists():
        sys.exit('results.md exists: the test is scored once')
    for p, h in json.loads((OUT / 'plan.json').read_text())['frozen'].items():
        assert sha(p) == h, f'{p} differs from the frozen file'
    T = tasks(); left = [t[2] for t in T if state(t[1], t[2]) == 'todo']
    assert len(left) <= len(T) / 10, f'{len(left)} tasks not run'
    days = sorted({t[1] for t in T if state(t[1], t[2]) == 'done'})
    where = lambda i: subprocess.run(['uv', 'run', '--script', 'scripts/where_skill.py', 'manifest'], env=dict(os.environ, WHERE_ISSUE=i), check=True,
                                     stdout=subprocess.DEVNULL)
    with ThreadPoolExecutor(6) as p:
        list(p.map(where, days))
    from multiprocessing import Pool
    import sept_test as ST
    from sept_test import S2, C, A, ci, ellipse_shape, NAMES
    with Pool(6) as p:
        p.map(C.cmd_features, [[i] for i in days]); p.map(S2.feats_issue, days)
    J = lambda p: json.loads(Path(p).read_text())
    base, cell = (lgb.Booster(model_file=p) for p in FROZEN[:2])
    M, kind, alpha, wc = J(FROZEN[2]), J(FROZEN[3])['kind'], J(FROZEN[4])['alpha'], J(FROZEN[5])['const'][0]
    reasons, fds = {}, []
    for _, issue, fire, _ in T:
        why = ST.why_excluded(issue, fire)[0]
        if why:
            reasons[why] = reasons.get(why, 0) + 1; continue
        z = np.load(C.FEAT / issue[:10].replace('-', '') / f'{fire}.npz')
        fds.append(dict(meta=json.loads(str(z['meta'])), X=z['X'], y_dom=z['y_dom'], y_rest=np.unpackbits(z['y_rest'])[:int(z['n_rest'])].astype(bool)))
    keep, XE, _ = S2.load_ext(fds); assert len(keep) == len(fds) > 0
    rows = []
    for fd, E in zip(fds, XE):
        m, X = fd['meta'], fd['X']; n, cap = m['n_obs'], len(fd['y_dom']) + len(fd['y_rest']); col = lambda c: E[:, NAMES.index(c)]
        d, e = col('dist_km'), ellipse_shape(np.nanmean(col('ws_mean')))[1]
        order = dict(ours=np.argsort(-base.predict(X), kind='stable'), elmfire=np.arange(len(X)), ring=np.argsort(d, kind='stable'),
                     ellipse=np.argsort(d * (1 - e * np.nan_to_num(col('wind_cos'))), kind='stable'))
        la = A.to_n(A.ridge_pred(M, A.area_feats(fd, cell.predict(X))[None])[0], m, kind, cap)
        geo = min(cap, max(1, round(np.sqrt(A.persist_n(m, alpha) * la)))); tight = min(cap, max(1, round(wc * geo)))
        r = dict(year=m['issue'][:4], issue=m['issue'], fire=m['fire'], group=m['group'], size_km2=m['size_km2'], n_obs=n, km2=n * m['cell'],
                 **{k: S2.iou(C.hits_at(fd, o, n), n, n) for k, o in order.items()}, n_geo=geo, n_plain=m['n_plain'],
                 ours_real=S2.iou(C.hits_at(fd, order['ours'], geo), geo, n), elmfire_real=S2.iou(m['plain_hits'], m['n_plain'], n),
                 n_tight=tight, h_tight=C.hits_at(fd, order['ours'], tight))
        rows.append(r)
    d = pd.DataFrame(rows); d.to_csv(OUT / 'rows.csv', index=False); d['cap'] = d.h_tight / d.n_obs
    f = lambda b: f'{b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}], better {b[3]}, worse {b[4]}'
    dif = lambda q, a, b: f(ci((q[a] - q[b]).values, q.group.values))
    L = [f'# The current model on 2018-2021 fires (entry 63): {len(d)} of {len(T)} sampled fire-days scored, {d.group.nunique()} fires', '',
         'Models trained on August 2026 only. Intervals resample fires. Scored once.', '', '| not scored because | fire-days |', '|---|---|']
    L += [f'| {k} | {v} |' for k, v in sorted(reasons.items(), key=lambda x: -x[1])]
    L += ['', '## Location: mean overlap (IoU) at the observed growth area', '', '| forecast | mean IoU | ours minus this |', '|---|---|---|',
          f'| ours | {d.ours.mean():.3f} | |'] + [f'| {k} | {d[k].mean():.3f} | {dif(d, "ours", k)} |' for k in ('elmfire', 'ring', 'ellipse')]
    L += ['', '## The whole forecast, with the area it would really have used', '', f'- ours {d.ours_real.mean():.3f}, ELMFIRE as it is '
          f'{d.elmfire_real.mean():.3f}: {dif(d, "ours_real", "elmfire_real")}', f'- median forecast area / observed: ours {(d.n_geo / d.n_obs).median():.2f}, '
          f'ELMFIRE {(d.n_plain / d.n_obs).median():.2f}', '', '## Tight worst case', '', f'- share of all growth inside {d.h_tight.sum() / d.n_obs.sum():.3f}, '
          f'mean per fire-day {d.cap.mean():.3f}, fire-days with at least 80% inside {(d.cap >= .8).mean():.3f}', '', '## By year', '',
          '| year | fire-days | ours | elmfire | ring | ellipse | ours - elmfire | whole forecast | growth in worst case |', '|' + '---|' * 9]
    L += [f'| {y} | {len(q)} | {q.ours.mean():.3f} | {q.elmfire.mean():.3f} | {q.ring.mean():.3f} | {q.ellipse.mean():.3f} | {dif(q, "ours", "elmfire")} | '
          f'{q.ours_real.mean():.3f} | {q.h_tight.sum() / q.n_obs.sum():.3f} |' for y, q in d.groupby('year')]
    L += ['', 'Caveats: ' + '; '.join(PLAN['caveats']) + '.']
    (OUT / 'results.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def cmd_check():
    T = tasks(); assert len(T) == len({t[2] for t in T}) == PER_YEAR * len(YEARS)
    cat = {r['id']: r for r in csv.DictReader(open(OUT / 'catalog.csv'))}
    for _, issue, fire, feds in T:
        d = dt.date.fromisoformat(issue[:10]); p = OUT / 'feds' / d.strftime('%Y%m%d')
        has = lambda t: any(str(f['properties']['id']) == feds for f in json.loads((p / f'{t}.json').read_text())['features'])
        assert cat[fire]['feds_id'] == feds and has(f'{d}-1200') and has(f'{d + dt.timedelta(1)}-0000'), fire
    print('ok')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'past_test.log')], force=True)
    {'sample': cmd_sample, 'run': cmd_run, 'score': cmd_score, 'check': cmd_check}[sys.argv[1]](*sys.argv[2:])
