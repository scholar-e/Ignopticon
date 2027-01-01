#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "netCDF4", "matplotlib"]
# ///
"""False alarms of the current frozen model on 2018-2021 fire-days that did not grow (MODELLING_LOG entry 65).

  sample   population.csv, then a random draw per year and stratum -> data/quiet_test/{tasks.txt,catalog.csv,sample.csv,plan.json,feds/}
  run      each fire-day: VIIRS, was there heat in the 6 h before (without it no forecast is issued)? Only then the multiday.py task. Resumable
  feats    cell features without reading the outcome -> feat/FIRE.npz
  score    once -> results.md, rows.csv
  check    self-checks"""
import collections, csv, datetime as dt, json, logging, os, shutil, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import past_test as PT   # also changes to the repo root

OUT = Path('data/quiet_test')
DRAW = {'fresh': 20, 'still': 60}   # per year. fresh: the outline grew at the issue overpass itself; still: it did not
SEED, SIMS, SCREENS = 1, 4, 8
PLAN = dict(
    population=f'12Z fire-days as entry 63 (same archive, incident match, uncontained, outline 18-72 h earlier, from {PT.FIRST}) but with growth '
               '<= 0.01 km2 at +12 h; the 1% without any +12 h outline are left out',
    sample=f'per year {DRAW}, default_rng({SEED}), drawn once, no top-up; every average is weighted back to the population (year x stratum)',
    no_forecast='no VIIRS heat within 3 km of the outline in the 6 h before the issue: no forecast is issued, so no false alarm, for ours and ELMFIRE alike',
    primary='among quiet fire-days with a forecast: share with at least 1 km2 of forecast growth, ours minus ELMFIRE as it is, 95% interval resampling fires',
    secondary=['shares at 0.5 and 5 km2, mean and median false area', 'AUC of forecast area, growing (entry 64, 139 fire-days) vs quiet: ours, ELMFIRE, '
               'recent growth rate x 12 h', 'at 1 km2: share of alarms on fires that did grow, in the natural mix', 'tight worst-case area on quiet days'],
    decision='none: nothing is tuned or adopted from it',
    caveats=['growth is FEDS growth: cloud, smoke or a missed overpass can hide real growth', 'the models were trained on growing fire-days only',
             'same input limits as entry 63'])
log = logging.getLogger('quiet_test')


def population():
    """[(year, fire, day, 'grow' | 'fresh' | 'still')], the rules of past_weather.cmd_fetch without its growth condition."""
    import numpy as np, past_weather as W
    Y = [int(y) for y in PT.YEARS]; H = W.H
    with ThreadPoolExecutor(8) as p:
        P = [r for q in p.map(W.month, [(y, m) for y in Y for m in range(5, 12)]) for r in q]; I = dict(p.map(W.incidents, Y))
    S = collections.defaultdict(dict); out = []
    for y, f, t, a, *box in P:
        S[y, f][t] = (a, box)
    for (y, f), s in S.items():
        ts = sorted(s)
        for k, t in enumerate(ts):
            if t.hour != 12 or t.date().isoformat() < PT.FIRST or t + H(12) not in s or not any(H(18) <= t - u <= H(72) for u in ts):
                continue
            w, so, e, no = s[t][1]; inc = I[y]; ms = (t - dt.datetime(1970, 1, 1)).total_seconds() * 1000
            dx = np.maximum(np.maximum(w - inc[:, 0], inc[:, 0] - e), 0); dy = np.maximum(np.maximum(so - inc[:, 1], inc[:, 1] - no), 0)
            hit = inc[(np.hypot(dx, dy) <= .05) & (inc[:, 2] <= ms)]
            if len(hit) and hit[0, 3] > ms:
                out.append((y, f'{y}-{f}', t.date().isoformat(), 'grow' if s[t + H(12)][0] > s[t][0] + .01 else
                            'fresh' if s[t][0] > s[ts[k - 1]][0] + .01 else 'still'))
    return out


def cmd_sample():
    import numpy as np
    if (OUT / 'tasks.txt').exists():
        sys.exit('tasks.txt exists: the sample is drawn once')
    pop = sorted(population()); size = collections.Counter((str(y), s) for y, _, _, s in pop)
    old = {(r['fire'], r['day']) for r in csv.DictReader(open('data/past_weather/rows.csv')) if r['year'] in PT.YEARS and r['day'] >= PT.FIRST}
    assert {(f, d) for _, f, d, s in pop if s == 'grow'} == old, 'the growing fire-days differ from entry 62'
    rng, pick = np.random.default_rng(SEED), []
    for y in PT.YEARS:
        for s, n in DRAW.items():
            q = [r for r in pop if str(r[0]) == y and r[3] == s]
            pick += [dict(year=y, fire=q[i][1], day=q[i][2], stratum=s, weight=len(q) / n) for i in rng.choice(len(q), n, replace=False)]
    pick.sort(key=lambda r: (r['day'], r['fire']))
    with ThreadPoolExecutor(8) as p:
        P = list(p.map(PT.outlines, pick))
    PT.write_cases(OUT, pick, P)
    for r, l in zip(pick, PT_tasks()):
        r['id'] = l[2]
    with open(OUT / 'sample.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, pick[0]); w.writeheader(); w.writerows(pick)
    (OUT / 'plan.json').write_text(json.dumps(dict(drawn=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
        population_size={' '.join(k): v for k, v in sorted(size.items())}, frozen={p: PT.sha(p) for p in PT.FROZEN}, **PLAN), indent=1) + '\n')
    log.info('%d fire-days of %d fires, population %s', len(pick), len({r['fire'] for r in pick}), dict(size))


def PT_tasks():
    return [l.split('\t') for l in (OUT / 'tasks.txt').read_text().split('\n') if l]


def screen(issue, fire, feds, env, f):
    """hot cells in the 6 h before the issue by the forecast's own rule (multiday.associate); kept in screen/FIRE.json."""
    import rasterio, multiday
    out = OUT / f'screen/{fire}.json'
    if not out.exists():
        root = Path('data/training/fires') / fire
        subprocess.run(['uv', 'run', '--script', 'scripts/build_fire_case.py', fire, '--catalog', str(OUT / 'catalog.csv'), '--issue', issue,
                        '--feds-fire-id', feds, '--steps', '2,3'], stdout=f, stderr=f, env=env, check=True)
        with rasterio.open(root / 'fire-state.tif') as s:
            hot = multiday.associate(json.loads((root / 'fire-observed.json').read_text()), issue, s.crs)[1]
        out.write_text(json.dumps(dict(hot=hot)))
    return json.loads(out.read_text())['hot']


def outcome(issue, fire):
    """'no heat', 'done', 'excluded' or 'todo'."""
    p = OUT / f'screen/{fire}.json'
    return 'no heat' if p.exists() and json.loads(p.read_text())['hot'] == 0 else PT.state(issue, fire)


def cmd_run(first=None):
    for d in ('logs', 'screen'):
        (OUT / d).mkdir(exist_ok=True)
    T = [(i, *t[1:]) for i, t in enumerate(PT_tasks())][:first and int(first)]; day = lambda t: dt.date.fromisoformat(t[1][:10])
    b = OUT / 'raw_before.json'   # files that were there before this test are never deleted
    if not b.exists():
        b.write_text(json.dumps([p for y in PT.YEARS for p in PT.raw_files(y)]))
    keep, lock, sims, scr, fm_lock = set(json.loads(b.read_text())), threading.Lock(), threading.Semaphore(SIMS), threading.Semaphore(SCREENS), threading.Lock()

    def job(t):
        i, issue, fire, feds = t; d = day(t)
        try:
            if outcome(issue, fire) != 'todo':
                return
            if shutil.disk_usage('/').free / 1e9 < PT.MIN_FREE_GB:
                log.error('%s not run: disk', fire); return
            env = dict(os.environ, FEDS_SNAP=str(OUT / 'feds' / d.strftime('%Y%m%d')), FEDS_SNAPSHOT_DIR=str(OUT / 'feds' / d.strftime('%Y%m%d')),
                       TASKS=str(OUT / 'tasks.txt'), CATALOG=str(OUT / 'catalog.csv'), LANDFIRE_YEAR='2016', LANDSCAPE_DEM='landfire',
                       LANDSCAPE_TILE='1024', WORKERS='4')
            with open(OUT / f'logs/{fire}.log', 'a') as f:
                go = lambda *c: subprocess.run(['uv', 'run', '--script', *c], stdout=f, stderr=f, env=env).returncode
                with scr:
                    hot = screen(issue, fire, feds, env, f)
                if hot:
                    with sims:
                        fm = f'data/perimeter_batch/gridmet_fm100_{d - dt.timedelta(1):%Y%m%d}.tif'
                        with fm_lock:
                            if not Path(fm).exists():
                                go('scripts/gridmet_fm100_tif.py', str(d - dt.timedelta(1)), fm)
                        go('scripts/multiday.py', 'task', str(i))
        except Exception as e:
            log.warning('%s failed: %r', fire, e)
        finally:
            with lock:   # raw files no waiting or running fire-day needs: VIIRS window is +-2 days, HRRR the day itself
                left.remove(t); need = {day(x) for x in left}
                for y in PT.YEARS:
                    for p, r in PT.raw_files(y).items():
                        if p not in keep and not any(abs((r - n).days) <= (0 if 'hrrr_' in p else 2) for n in need):
                            os.remove(p)
                log.info('%s %s, %d left, %.0f GB free', fire, outcome(issue, fire), len(left), shutil.disk_usage('/').free / 1e9)
    for _ in range(2):   # the second pass retries unexpected failures once
        left = list(T)
        with ThreadPoolExecutor(SIMS + SCREENS) as p:
            list(p.map(job, T))
    log.info('RUN FINISHED %s', dict(collections.Counter(outcome(t[1], t[2]) for t in T)))


def feat(t):
    import numpy as np, cell_rank as C
    issue, fire = t; out = OUT / f'feat/{fire}.npz'
    if not out.exists():
        C.S.set_issue(issue); C.wc.ws.ISSUE, C.wc.ws.DAY, C.wc.ws.MULTI = C.S.W.ISSUE, C.S.W.DAY, C.S.W.MULTI
        meta, X, _, rest = C.features(fire, C.ROOT / f'data/perimeter_batch/{fire}/runs/physics3/adj1/outputs', issue, truth=False)
        np.savez_compressed(out, X=X, n_rest=len(rest), meta=json.dumps(meta))


def cmd_feats():
    from multiprocessing import Pool
    (OUT / 'feat').mkdir(exist_ok=True)
    with Pool(6) as p:
        p.map(feat, [(t[1], t[2]) for t in PT_tasks() if outcome(t[1], t[2]) == 'done'], chunksize=1)
    log.info('%d feature files', len(list((OUT / 'feat').glob('*.npz'))))


def boot(f, d, B=4000):
    """f(weights) over the rows of d: value and 95% interval, resampling whole fires."""
    import numpy as np
    u, ix = np.unique(d.fire, return_inverse=True); rng = np.random.default_rng(0); w = d.w.values
    b = [f(w * np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[ix]) for _ in range(B)]
    return f(w), *np.nanpercentile(b, [2.5, 97.5])


def auc(x, y, w):
    """weighted chance that a growing fire-day (y) scores higher than a quiet one, ties half."""
    import numpy as np
    a, b, wa, wb = x[y], x[~y], w[y], w[~y]
    return float((((a[:, None] > b) + .5 * (a[:, None] == b)) * wa[:, None] * wb).sum() / (wa.sum() * wb.sum()))


def cmd_score():
    import lightgbm as lgb, numpy as np, pandas as pd, area_learn as A
    if (OUT / 'results.md').exists():
        sys.exit('results.md exists: the test is scored once')
    for p, h in json.loads((OUT / 'plan.json').read_text())['frozen'].items():
        assert PT.sha(p) == h, f'{p} differs from the frozen file'
    J = lambda p: json.loads(Path(p).read_text()); F = PT.FROZEN
    cell = lgb.Booster(model_file=F[1]); M, kind, alpha, wc = J(F[2]), J(F[3])['kind'], J(F[4])['alpha'], J(F[5])['const'][0]
    rows = []
    for r in csv.DictReader(open(OUT / 'sample.csv')):
        o = outcome(f'{r["day"]}T12:00', r['id']); q = dict(id=r['id'], fire=r['fire'], year=r['year'], stratum=r['stratum'], w=float(r['weight']), outcome=o)
        if o == 'done':
            z = np.load(OUT / f'feat/{r["id"]}.npz'); m = json.loads(str(z['meta'])); X = z['X']; cap = len(X) + int(z['n_rest'])
            la = A.to_n(A.ridge_pred(M, A.area_feats(dict(meta=m, X=X), cell.predict(X))[None])[0], m, kind, cap)
            n = min(cap, max(1, round(np.sqrt(A.persist_n(m, alpha) * la))))   # as past_test.cmd_score
            q.update(ours=n * m['cell'], elmfire=m['n_plain'] * m['cell'], worst=min(cap, max(1, round(wc * n))) * m['cell'],
                     rate=(m['rate_cells_h'] or 0) * m['cell'] * 12, size_km2=m['size_km2'])
        rows.append(q)
    a = pd.DataFrame(rows); left = a.outcome.isin(['todo']).sum(); assert left <= len(a) / 10, f'{left} not run'
    a.to_csv(OUT / 'rows.csv', index=False); d = a[a.outcome == 'done'].reset_index(drop=True); ran = a[a.outcome.isin(['done', 'no heat'])].reset_index(drop=True)
    avg = lambda x: (lambda w: (x * w).sum() / w.sum()); s = lambda b, k=3: f'{b[0]:.{k}f} [{b[1]:.{k}f}, {b[2]:.{k}f}]'
    L = [f'# False alarms on quiet 2018-2021 fire-days (entry 65): {len(a)} sampled, {len(d)} with a forecast, {d.fire.nunique()} fires', '',
         'Frozen models, scored once. Weighted to all quiet fire-days; intervals resample fires.', '', '| outcome | grew at the issue overpass | did not |', '|---|---|---|']
    L += [f'| {o} | {((a.outcome == o) & (a.stratum == "fresh")).sum()} | {((a.outcome == o) & (a.stratum == "still")).sum()} |' for o in sorted(a.outcome.unique())]
    hs = boot(avg((ran.outcome == 'done').values.astype(float)), ran)
    L += ['', f'Share of quiet fire-days that get a forecast at all: {s(hs)}.', '', '## Quiet fire-days with a forecast', '',
          '| forecast growth of at least | ours | ELMFIRE | ours minus ELMFIRE |', '|---|---|---|---|']
    for t in (.5, 1, 5):
        x, y = (d.ours >= t).values * 1., (d.elmfire >= t).values * 1.
        L.append(f'| {t} km2{" (primary)" if t == 1 else ""} | {s(boot(avg(x), d))} | {s(boot(avg(y), d))} | {s(boot(avg(x - y), d))} |')
    wq = lambda x, w: np.sort(x)[np.searchsorted(np.cumsum(w[np.argsort(x)]), w.sum() / 2)]
    L += ['', '| false area, km2 | mean | median |', '|---|---|---|'] + [f'| {k} | {s(boot(avg(d[c].values), d), 2)} | {wq(d[c].values, d.w.values):.2f} |'
          for k, c in (('ours', 'ours'), ('ELMFIRE', 'elmfire'), ('our tight worst case', 'worst'))]
    # growing fire-days of entry 64, weighted to their population (incl. those without a forecast)
    g = pd.read_csv('data/past_test/rows.csv'); c = g.km2 / g.n_obs; pop = J('data/past_test/plan.json')['population_size']
    R = [json.loads(str(np.load(f'data/cell_rank/feat/{i.replace("-", "")}/{f}.npz')['meta'])) for i, f in zip(g.issue, g.fire)]
    g = pd.DataFrame(dict(fire=g.year.astype(str) + '-F' + (g.group % 1000000).astype(str), w=g.year.map(lambda y: pop[str(y)] / PT.PER_YEAR), ours=g.n_geo * c,
                          elmfire=g.n_plain * c, rate=[(m['rate_cells_h'] or 0) * m['cell'] * 12 for m in R], grew=True))
    b = pd.concat([g, d.assign(grew=False)], ignore_index=True); y = b.grew.values
    f = {k: (lambda w, v=b[k].values: auc(v, y, w)) for k in ('ours', 'elmfire', 'rate')}
    L += ['', f'## Telling growing ({len(g)}, entry 64) from quiet ({len(d)}) fire-days by forecast area (0.5 = chance)', '', '| forecast | AUC |', '|---|---|',
          f'| ours | {s(boot(f["ours"], b))} |', f'| ELMFIRE | {s(boot(f["elmfire"], b))} |', f'| recent growth rate x 12 h | {s(boot(f["rate"], b))} |',
          f'| ours minus ELMFIRE | {s(boot(lambda w: f["ours"](w) - f["elmfire"](w), b))} |', f'| ours minus recent rate | {s(boot(lambda w: f["ours"](w) - f["rate"](w), b))} |',
          '', '## Alarm = forecast growth of at least 1 km2, natural mix of fire-days with a forecast', '',
          '| forecast | growing days alarmed | quiet days alarmed | alarms on fires that grew |', '|---|---|---|---|']
    for k in ('ours', 'elmfire'):
        z = (b[k] >= 1).values * 1.
        L.append(f'| {k} | {s(boot(lambda w: (z * w * y).sum() / (w * y).sum(), b))} | {s(boot(lambda w: (z * w * ~y).sum() / (w * ~y).sum(), b))} | '
                 f'{s(boot(lambda w: (z * w * y).sum() / (z * w).sum(), b))} |')
    L += ['', f'Without any forecast rule, {(b.w * y).sum() / b.w.sum():.3f} of fire-days with a forecast grew.', '', '| year | with forecast | ours >= 1 km2 | ELMFIRE >= 1 km2 |', '|---|---|---|---|']
    L += [f'| {yr} | {len(q)} | {np.average(q.ours >= 1, weights=q.w):.3f} | {np.average(q.elmfire >= 1, weights=q.w):.3f} |' for yr, q in d.groupby('year')]
    L += ['', 'Caveats: ' + '; '.join(PLAN['caveats']) + '.']
    (OUT / 'results.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def cmd_check():
    import numpy as np, cell_rank as C
    x, y = np.array([3., 1, 2, 1]), np.array([True, True, False, False]); assert auc(x, y, np.ones(4)) == 2.5 / 4 and auc(x, y, np.array([1, 0, 1, 1.])) == 1
    f = sorted((C.FEAT / '20260820').glob('*.npz'))[0]   # outcome-free features equal the cached ones
    C.S.set_issue('2026-08-20T12:00'); C.wc.ws.ISSUE, C.wc.ws.DAY, C.wc.ws.MULTI = C.S.W.ISSUE, C.S.W.DAY, C.S.W.MULTI
    m, X, _, _ = C.features(f.stem, C.ROOT / f'data/perimeter_batch/{f.stem}/runs/physics3/adj1/outputs', '2026-08-20T12:00', truth=False)
    z = np.load(f); assert np.allclose(z['X'], X, equal_nan=True) and json.loads(str(z['meta']))['n_plain'] == m['n_plain']
    if (OUT / 'sample.csv').exists():
        T, S = PT_tasks(), list(csv.DictReader(open(OUT / 'sample.csv')))
        assert [t[2] for t in T] == [r['id'] for r in S] and len({t[2] for t in T}) == len(T) == sum(DRAW.values()) * 4
        for (_, issue, _, feds) in T:
            dd = dt.date.fromisoformat(issue[:10]); p = OUT / 'feds' / d8(dd)
            ar = lambda n: next(q['properties']['area_km2'] for q in json.loads((p / f'{n}.json').read_text())['features'] if str(q['properties']['id']) == feds)
            assert ar(f'{dd + dt.timedelta(1)}-0000') - ar(f'{dd}-1200') <= .01, issue
    print('ok')


def d8(d):
    return d.strftime('%Y%m%d')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'quiet_test.log')], force=True)
    {'sample': cmd_sample, 'run': cmd_run, 'feats': cmd_feats, 'score': cmd_score, 'check': cmd_check}[sys.argv[1]](*sys.argv[2:])
