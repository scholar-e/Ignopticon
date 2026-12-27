#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""One-time test of the frozen "base + hot + grow" location model on a random sample of September 2026 fire-days (entry 59).

  freeze   train `base` and `new` on the Aug 2-30 fire-days (screen2 recipe) -> data/sept_test/model_*.txt, rule.json
  sample   eligibility prefilter on tasks.txt (the FOCUS=0 manifest), one random draw -> tasks_sample.txt, sample.json
  feats    screen2 extra features of the sampled issues
  score    once: frozen models on the sampled fire-days -> results.md, rows.csv
  check    self-checks of the prefilter and the bootstrap

Env SEPT_OUT: directory of tasks_sample.txt and of the score outputs (default data/sept_test; scratch for dry runs)."""
import datetime as dt, glob, hashlib, json, logging, os, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen2 as S2
from weather_area import ellipse_shape

C, A = S2.C, S2.A
MODELS = C.ROOT / 'data/sept_test'
OUT = Path(os.environ.get('SEPT_OUT', MODELS)).resolve()
GROUPS = {'base': [], 'new': ['hot', 'grow']}
NAMES = C.FEATS + S2.ENAMES
N_SAMPLE, SEED = 240, 0
HISTORY = ['data/sept_test/feds_prev', 'earth/public/data/fires/feds/2026/09']   # what build_fire_case reads (Aug 31 for Sep 3)
PLAN = dict(
    population='12Z issues Sep 3-29 2026; FEDS fires known at issue, matched to WFIGS, uncontained at issue (multiday.py manifest, FOCUS=0), '
               'with a FEDS perimeter at or before issue no older than 00Z three days before it (the case can start)',
    sample=f'simple random sample of {N_SAMPLE} tasks over all eligible fire-days pooled (all if fewer), numpy default_rng({SEED}), drawn once; '
           'no top-up, no stopping rule',
    primary='mean IoU at the observed growth area, new - base, paired; 95% interval resampling fires (all days together), 10000 resamples, seed 0',
    secondary=['same difference at the persistence area (alpha 3); intervals resampling days', 'fires whose FEDS id is not in the Aug 2-30 training set',
               'ELMFIRE order, even ring, wind ellipse at the observed area, and new minus each'],
    decision='candidate for adoption only if the primary interval is above 0 and the persistence-area difference is not negative; '
             'otherwise keep the current model; report either way',
    caveats=['feature set picked as best of 9 on used days: expect less than +0.020', 'about 100 scorable fire-days: interval about +-0.013 or wider',
             'large-fire FEDS archive only', 'WFIGS containment dates as recorded now'])
log = logging.getLogger('sept_test')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cmd_freeze():
    import lightgbm as lgb
    if (MODELS / 'rule.json').exists():
        sys.exit('rule.json exists: the models are frozen')
    MODELS.mkdir(parents=True, exist_ok=True)
    fds, XE, _ = S2.load_ext(C.load_all(S2.DAYS))
    assert len(fds) == 714, len(fds)
    rule = dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), trained_on='Aug 2-30 12Z fire-days with extra features',
                n=len(fds), params=dict(C.PARAMS, num_threads=14), rounds=C.ROUNDS,
                training_fires=sorted({fd['meta']['group'] for fd in fds}), models={}, plan=PLAN)
    for name, groups in GROUPS.items():
        cols = S2.cols_for(groups); m = S2.train(fds, XE, cols=cols); f = MODELS / f'model_{name}.txt'
        m.save_model(str(f)); r = lgb.Booster(model_file=str(f))
        assert all(np.array_equal(m.predict(X[:, cols]), r.predict(X[:, cols])) for X in XE), f'{name}: reloaded model predicts differently'
        rule['models'][name] = dict(file=f.name, sha256=sha(f), columns=[NAMES[i] for i in cols])
        log.info('%s frozen, %d columns, reload identical on %d fire-days', name, len(cols), len(XE))
    (MODELS / 'rule.json').write_text(json.dumps(rule, indent=1) + '\n')


def snapshots(dirs):
    out = []
    for p in [p for d in dirs for p in glob.glob(str(C.ROOT / d / '*-*.json'))]:
        d = json.load(open(p))
        out.append((dt.datetime.fromisoformat(d['time'].rstrip('Z')), {str(f['properties']['id']) for f in d['features']}))
    return out


def startable(issue, feds, snaps):
    """build_fire_case -> fire_observations.perimeters: window [issue day - 2 - 1 day, ...]; the start needs one at or before issue."""
    t = dt.datetime.fromisoformat(issue); lo = t.replace(hour=0) - dt.timedelta(days=3)
    return any(lo <= s <= t and feds in ids for s, ids in snaps)


def draw(lines):
    if len(lines) <= N_SAMPLE:
        return lines
    return [lines[i] for i in sorted(np.random.default_rng(SEED).choice(len(lines), N_SAMPLE, replace=False))]


def cmd_sample():
    if (OUT / 'tasks_sample.txt').exists():
        sys.exit('tasks_sample.txt exists: the sample is drawn once')
    lines = [l for l in (OUT / 'tasks.txt').read_text().split('\n') if l]
    snaps = snapshots(HISTORY)
    el = [l for l in lines if startable(l.split('\t')[1], l.split('\t')[3], snaps)]
    s = draw(el)
    (OUT / 'sample.json').write_text(json.dumps(dict(drawn=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), seed=SEED,
                                                     manifest_tasks=len(lines), eligible=len(el), sampled=len(s), snapshots=len(snaps)), indent=1) + '\n')
    (OUT / 'tasks_sample.txt').write_text('\n'.join(s) + '\n')
    log.info('manifest %d, eligible %d, sampled %d', len(lines), len(el), len(s))


def sampled():
    """[(issue, fire, feds)] of the drawn tasks."""
    return [tuple(l.split('\t')[1:4]) for l in (OUT / 'tasks_sample.txt').read_text().split('\n') if l]


def cmd_feats():
    from multiprocessing import Pool
    with Pool(4) as p:
        for issue, n in p.imap_unordered(S2.feats_issue, sorted({s[0] for s in sampled()})):
            log.info('%s: %d fire-days written', issue[:10], n)


def ci(diff, group, B=10000):
    """(mean, lo, hi, better, worse): mean of diff, 95% interval from resampling whole groups (weather_area.boot_days, as numbers)."""
    u, ix = np.unique(group, return_inverse=True); s, n = np.bincount(ix, diff), np.bincount(ix)
    k = np.random.default_rng(0).integers(0, len(u), (B, len(u))); m = s[k].sum(1) / n[k].sum(1)
    return float(np.mean(diff)), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), int((diff > 0).sum()), int((diff < 0).sum())


def why_excluded(issue, fire):
    day = issue[:10].replace('-', '')
    st = C.ROOT / f'data/multiday/status/{day}/{fire}.json'
    if not st.exists():
        return 'not run', False
    st = json.loads(st.read_text()); done = st['status'] in ('complete', 'partial')
    if not done:
        return f"run {st['status']}: {st.get('error', '')[:90]}", False
    man = json.loads((C.ROOT / f'data/where_skill/{day}/manifest.json').read_text())
    if fire in man['excluded']:
        return man['excluded'][fire][:90], done
    f = C.FEAT / day / f'{fire}.npz'
    if not f.exists():
        return 'no cell features', done
    if json.loads(str(np.load(f)['meta']))['n_obs'] == 0:
        return 'no observed growth among candidate cells', done
    if not (S2.FEAT2 / day / f'{fire}.npz').exists():
        return 'no extra features', done
    return None, done


def cmd_score():
    import lightgbm as lgb
    if (OUT / 'results.md').exists():
        sys.exit('results.md exists: the test is scored once')
    rule = json.loads((MODELS / 'rule.json').read_text()); models = {}
    for name, r in rule['models'].items():
        assert sha(MODELS / r['file']) == r['sha256'], f'{name}: model file differs from the frozen one'
        assert r['columns'] == [NAMES[i] for i in S2.cols_for(GROUPS[name])], f'{name}: feature columns changed'
        models[name] = (lgb.Booster(model_file=str(MODELS / r['file'])), [NAMES.index(c) for c in r['columns']])
    S = sampled(); reasons = {}; completed = 0; fds = []
    for issue, fire, feds in S:
        why, done = why_excluded(issue, fire); completed += done
        if why:
            reasons[why] = reasons.get(why, 0) + 1; continue
        z = np.load(C.FEAT / issue[:10].replace('-', '') / f'{fire}.npz')
        fds.append(dict(meta=json.loads(str(z['meta'])), X=z['X'], y_dom=z['y_dom'], y_rest=np.unpackbits(z['y_rest'])[:int(z['n_rest'])].astype(bool)))
    keep, XE, _ = S2.load_ext(fds)
    assert len(keep) == len(fds) > 0
    col = lambda X, n: X[:, NAMES.index(n)]; rows = []
    for fd, X in zip(keep, XE):
        m = fd['meta']; n = m['n_obs']; d = col(X, 'dist_km'); e = ellipse_shape(np.nanmean(col(X, 'ws_mean')))[1]
        n_per = min(len(fd['y_dom']) + len(fd['y_rest']), A.persist_n(m, S2.ALPHA))
        order = {k: np.argsort(-mo.predict(X[:, c]), kind='stable') for k, (mo, c) in models.items()}
        order.update(elmfire=np.arange(len(d)), ring=np.argsort(d, kind='stable'),
                     ellipse=np.argsort(d * (1 - e * np.nan_to_num(col(X, 'wind_cos'))), kind='stable'))
        r = dict(issue=m['issue'], fire=m['fire'], group=m['group'], n_obs=n, n_per=n_per, new_fire=m['group'] not in rule['training_fires'])
        for k, o in order.items():
            r[k] = S2.iou(C.hits_at(fd, o, n), n, n)
        for k in ('base', 'new'):
            r[f'{k}_per'] = S2.iou(C.hits_at(fd, order[k], n_per), n_per, n)
        rows.append(r)
    d = pd.DataFrame(rows); d.to_csv(OUT / 'rows.csv', index=False)
    fmt = lambda b: f'{b[0]:+.4f} [{b[1]:+.4f}, {b[2]:+.4f}], better {b[3]}, worse {b[4]}'
    prim = ci((d.new - d.base).values, d.group.values)
    per = ci((d.new_per - d.base_per).values, d.issue.values)
    adopt = prim[1] > 0 and per[0] >= 0
    L = [f'# September test of base + hot + grow (entry 59), models frozen {rule["frozen"]}', '',
         f'Sampled {len(S)}, runs completed {completed}, scorable {len(d)} fire-days of {d.group.nunique()} fires on {d.issue.nunique()} issue days.', '',
         '| excluded because | fire-days |', '|---|---|'] + [f'| {k} | {v} |' for k, v in sorted(reasons.items(), key=lambda x: -x[1])]
    L += ['', f'## Primary: mean IoU at the observed area (base {d.base.mean():.4f}, new {d.new.mean():.4f}); interval resamples fires', '',
          f'- new - base: {fmt(prim)}', '', f'**Decision: {"candidate for adoption" if adopt else "keep the current model"}.** '
          '(Rule: primary interval above 0 and persistence-area difference not negative.)', '', '## Secondary', '',
          f'- persistence area (base {d.base_per.mean():.4f}, new {d.new_per.mean():.4f}), new - base, days resampled: {fmt(per)}',
          f'- observed area, new - base, days resampled: {fmt(ci((d.new - d.base).values, d.issue.values))}']
    q = d[d.new_fire]
    if len(q):
        L.append(f'- fires not in the training set ({len(q)} fire-days, {q.group.nunique()} fires; base {q.base.mean():.4f}, new {q.new.mean():.4f}), '
                 f'fires resampled: {fmt(ci((q.new - q.base).values, q.group.values))}; days resampled: {fmt(ci((q.new - q.base).values, q.issue.values))}')
    L += ['', '| order (observed area) | mean IoU | new minus this (days resampled) |', '|---|---|---|', f'| new | {d.new.mean():.4f} | |']
    L += [f'| {k} | {d[k].mean():.4f} | {fmt(ci((d.new - d[k]).values, d.issue.values))} |' for k in ('base', 'elmfire', 'ring', 'ellipse')]
    L += ['', 'Caveats: ' + '; '.join(PLAN['caveats']) + '.']
    (OUT / 'results.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def cmd_check():
    s = [(dt.datetime(2026, 8, 31, 0), {'a'}), (dt.datetime(2026, 9, 3, 12), {'b'}), (dt.datetime(2026, 9, 4, 0), {'c'})]
    assert startable('2026-09-03T12:00', 'a', s) and not startable('2026-09-04T12:00', 'a', s)
    assert startable('2026-09-03T12:00', 'b', s) and not startable('2026-09-03T12:00', 'c', s)   # nothing after the issue
    x = [str(i) for i in range(500)]
    assert len(draw(x)) == N_SAMPLE and draw(x) == draw(x) and draw(x[:10]) == x[:10]
    m, lo, hi, b, w = ci(np.array([.1, .1, .1]), np.array(['a', 'a', 'b']), 200)
    assert abs(m - .1) < 1e-12 and abs(lo - .1) < 1e-12 and abs(hi - .1) < 1e-12 and (b, w) == (3, 0)
    print('ok')


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                        handlers=[logging.StreamHandler(sys.stdout)], force=True)
    {'freeze': cmd_freeze, 'sample': cmd_sample, 'feats': cmd_feats, 'score': cmd_score, 'check': cmd_check}[sys.argv[1]]()
