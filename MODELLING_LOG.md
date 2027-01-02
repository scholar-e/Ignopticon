# Modelling log

What changed in the fire modelling science, in order: the assumption or method, why, the evidence (numbers), and what is still uncertain. Code and data plumbing that doesn't change the science stays out (see PLAN.md and git). Newest entries at the bottom. Scores are from `scripts/heat_frames.py`:
- **CSI:** predicted against observed VIIRS hot cells per overpass, with one 375 m cell of offset allowed.
- **IoU:** burned area against the FEDS perimeter.

Higher is better for both. "In-sample" means the setting was chosen on the same observations it's scored on.

## Test case
Widemouth 2, Utah (centre -112.37, 38.79). The grid is a 60 km box, 375 m cells for the observations, azimuthal equidistant. FEDS area by date:

| Time (UTC) | Burned |
|---|---|
| Aug 1 00Z | 19 km² |
| Aug 2 00Z | 255 km² (blow-up on Aug 1, with almost no VIIRS detections that day) |
| Aug 2 12Z | 296 km² |
| Aug 3 00Z | 363 km² |
| Aug 3 12Z | 373 km² |
| Aug 4 00Z | 445 km² |
| Aug 5 00Z | 484 km² |
| Aug 6 00Z | 508 km² |
| Aug 6 12Z | 526 km² |

Growth happens almost entirely in the afternoon burning periods. Overnight it's 1–10 km².

---

## 2026-11-14 (event day 1)

### 1. Baseline before ELMFIRE: wind-driven ellipse (M2)
- **Method:** constant head rate of spread downwind from cells seen burning in the 4 h before issue. Length-to-breadth from the GFS 10 m wind (FBP). No fuel, terrain, or wind change over time.
- **Result:** issued Aug 2 12Z. The best head rate was 0.02 m/s: mean CSI 0.30, IoU 0.68 at Aug 3 00Z. No growth at all gives CSI 0.00 but IoU 0.66.
- **Lesson:** perimeter IoU barely separates runs, because the starting area dominates it. Overpass CSI does separate them, so CSI is the main score.
- **Caveat:** its FRP was ~20x below observed.

### 2. Plain ELMFIRE forecast (model A), first version
- **Engine:** ELMFIRE 1.1, upstream f4927b7. Rothermel surface spread with Scott & Burgan FBFM40 fuel models, a level-set front, and crown fire by its defaults. No spotting or suppression.
- **Fuels and terrain:**
  - LANDFIRE LF2025 FBFM40, canopy cover/height/base height/bulk density, and USGS 3DEP elevation.
  - Fetched at 30 m in UTM 12N, then resampled to 37.5 m on the observation grid (each 375 m cell split 10×10). Nearest neighbour for categorical and canopy layers, bilinear for elevation.
  - Slope and aspect from elevation by Horn's method.
  - Dominant fuels: GS2 (122) 21%, GR2 (102) 18%, GS1 (121) 13%, SH5 (145) 11%.
- **Weather:** from the HRRR forecast run at the issue time (f00–f24), not later analyses, so the forecast uses only what was known then.
  - Wind: 10 m wind × 0.87 gives the 20-ft wind ELMFIRE expects (log profile, ~0.03 m roughness). HRRR's grid-relative components are rotated to true north.
  - A first version had a rotation error: HRRR gives lon_0 as 262.5. It is fixed, and wind now agrees with GFS at Aug 2 18Z (241° vs 242°).
  - Dead fuel moisture: 1-h = Simard (1968) equilibrium moisture from 2 m T and RH, clipped to 2–35%. 10-h = 1-h + 1, 100-h = 1-h + 2. These are crude lags, to be fitted.
  - Live moisture is constant: herbaceous 30%, woody 60%.
  - Weather lives on the 375 m grid; ELMFIRE interpolates it bilinearly.
- **Initial state:** every cell burned by issue (the fire state's arrival time ≤ issue) starts burning. Its whole perimeter is a front.
- **Result (Aug 2 12Z issue):**
  - Burned 904 km² by Aug 3 00Z against FEDS 363 (IoU 0.39), and 1,445 km² by Aug 3 12Z against 373 (IoU 0.26).
  - CSI 0.04–0.10, against 0.30 for the ellipse.
  - Its FRP is the right order of magnitude (91–110 GW against 7–42 GW observed). The ellipse was 20x low.
- **Interpretation:** a 2.5–4x overprediction of area.

### 3. Spread multiplier × live herbaceous moisture sweep (first calibration, in-sample)
- **Settings:** spread multiplier (ELMFIRE's `adj` raster) of 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.6 or 1.0, against live herbaceous moisture of 30% or 90%. 16 members, Aug 2 12Z issue, same initial state as entry 2.
- **Result:**
  - Best: multiplier 0.05 with LH 90%. Mean CSI 0.34 (against the ellipse's 0.30), IoU 0.71 / 0.69, 360 km² against FEDS 363.
  - Scores improve monotonically toward the slowest setting, and LH 90% beats 30% at every multiplier.
  - Even the best run predicts 410–520 hot cells per overpass, where 121–310 were observed.
- **Interpretation:**
  - The optimum sits at the edge of the range, and a ×0.05 multiplier is too large to be a physical calibration constant. The model is systematically wrong elsewhere.
  - Leading hypothesis: the initial state. Igniting the whole ~250 km² perimeter makes edges spread that had long gone quiet.

### 4. Initial state from hotspots: burning edges (M3)
- **Change:** cells seen hot by any VIIRS overpass in the 6 h before issue start burning. The rest of the area burned by issue becomes non-burnable (fuel model 99), so quiet edges can't spread.
- **Detections:** S-NPP, NOAA-20 and NOAA-21 active fires, Jul 30–Aug 5. S-NPP has no granules Aug 3–5. There are 25 overpasses over the fire from Aug 2 to Aug 5.
- **At Aug 2 12Z:** 1,025 of the 1,644 burned 375 m cells were hot in the night passes (08:48–10:30Z), and 619 became non-burnable.
- **Caveats:**
  - Many hot cells are smouldering interior rather than fronts. They're harmless here because non-burnable cells surround them, but they inflate the predicted heat.
  - A 375 m hot cell ignites all 100 of its 37.5 m model cells, so the front starts up to ~190 m outward of where it really is.
  - A quiet edge stays non-burnable for the whole 24 h, even if it would have rekindled.
  - Results are pending (entry 5).

### 5. Multi-day evaluation: four 24 h forecasts, scored within their horizon
- **Setup:** issue times at 12Z on Aug 2, 3, 4 and 5 (before each burning period). Each forecast uses its issue time's HRRR run and starts from the burning edges (entry 4).
- **Scored on:**
  - Overpasses in (issue, issue + 24 h]: 7, 5, 6 and 3 per day. Scoring a 24 h forecast on later overpasses would count its silence after +24 h as misses, which an early pass did.
  - The FEDS perimeter at +24 h.
- **Comparison runs:** no growth (the area burned at issue, persisted), and ELMFIRE started from the whole burned area (the entry 2 start) at the same settings.
- **Live herbaceous moisture:** 90% everywhere below, except where noted.

| Run | CSI Aug 2 | Aug 3 | Aug 4 | Aug 5 | Mean CSI | IoU at +24 h (Aug 2 / 3 / 4 / 5) |
|---|---|---|---|---|---|---|
| No growth | 0 | 0 | 0 | 0 | 0 | 0.59 / 0.77 / 0.86 / 0.89 |
| Whole burned area, ×0.1 | 0.30 | 0.14 | 0.18 | 0.10 | 0.18 | 0.65 / 0.69 / 0.77 / 0.78 |
| Burning edges, ×0.02 | 0.33 | 0.28 | 0.36 | 0.30 | 0.32 | 0.66 / 0.79 / 0.89 / 0.90 |
| **Burning edges, ×0.05** | 0.31 | 0.34 | 0.45 | 0.32 | **0.35** | 0.65 / 0.80 / 0.89 / 0.90 |
| Burning edges, ×0.1 | 0.31 | 0.34 | 0.44 | 0.29 | 0.35 | 0.64 / 0.80 / 0.90 / 0.91 |
| Burning edges, ×0.2 | 0.26 | 0.32 | 0.44 | 0.26 | 0.32 | 0.61 / 0.82 / 0.91 / 0.91 |
| Burning edges, ×0.2, live herbaceous moisture 30% | 0.22 | 0.29 | 0.40 | 0.26 | 0.29 | 0.54 / 0.82 / 0.91 / 0.91 |
| Burning edges, ×0.5 | 0.18 | 0.21 | 0.27 | 0.18 | 0.21 | 0.52 / 0.82 / 0.88 / 0.87 |
| Burning edges, ×1.0 | 0.12 | 0.11 | 0.11 | 0.10 | 0.11 | 0.41 / 0.76 / 0.77 / 0.76 |

- **Out-of-sample score:**
  - Choose the spread multiplier on three days, by mean CSI, and score it on the fourth. Repeat for each day.
  - The choice is ×0.05 every time.
  - Held-out CSI: 0.31, 0.34, 0.45 and 0.32, mean **0.36**. This is the first honest number for plain ELMFIRE (model A) on this fire.
  - The no-growth baseline scores 0, and the ellipse baseline 0.30, but the ellipse was scored only on Aug 2 and was itself tuned on it.
- **Burning edges beat the whole-burned-area start:**
  - On Aug 3–5, CSI 0.34 / 0.45 / 0.32 against 0.14 / 0.18 / 0.10.
  - On Aug 2 the two are equal, when most of the edge was hot anyway.
  - The whole-area start overpredicts area by 18–25% at +24 h, the edge start by −2% to −12%.
- **The slowdown is still there:**
  - The best multiplier is still ×0.05–0.1. Starting from burning edges did not remove the 10–20x slowdown, so the leading hypothesis of entry 3 explains the overprediction on Aug 3–5, but not the slow spread.
  - Remaining suspects:
    - the 375 m hot cells igniting whole blocks, which puts the front too far out;
    - HRRR wind too strong at 20 ft over this terrain;
    - the crude dead-moisture lags, and constant live moisture (wetter is better everywhere tried, so cured-grass assumptions may be wrong);
    - fuel model mapping;
    - suppression, which isn't modelled.
- **Area versus hot cells:** IoU at +24 h is 0.80–0.91 on Aug 3–5, but no growth already reaches 0.77–0.89 there. The gain shows mostly in CSI, i.e. where the fire is burning, not in total area.
- **Runtime:** with each run allowed on any core (`mpirun --bind-to none`), 32 forecasts took 8.7 min on 16 cores (~2.6 CPU-min each).

## 2026-11-15 (event day 2)

### 6. Leak-free initial state, and what it exposed
- **The leak:** the fire-state raster gives cells that were never seen hot an arrival halfway between FEDS snapshots, and that uses the snapshot after the cell entered the perimeter. A forecast issued between snapshots therefore knew part of the next perimeter. It barely matters at 12Z issues (the 12Z snapshot is known then), but it would hand model B's mid-afternoon restarts the coming 00Z perimeter.
- **Change:** with OBSERVED given, the area burned at issue is rebuilt from what was known then only: every cell seen hot by issue, plus the latest FEDS perimeter at or before issue.
- **First version, and why it failed:**
  - It made everything in that perimeter non-burnable except the hot cells. CSI collapsed: within-horizon pooled CSI 0.06–0.09, against 0.3–0.45 with the old start.
  - Cause: FEDS perimeters are drawn around detection footprints, so they include the actively burning zone. Cells inside the 12Z perimeter but still burning that afternoon could no longer burn. Aug 4: 39–43 predicted detections per afternoon pass against 92–131 observed (the old start predicted ~110).
  - The old start avoided this only through the leak: its state gave those cells a post-issue arrival from their later detections, so they stayed fuel.
  - The scoring was checked and is not the cause: the same run scores identically against the Aug 5 and Aug 6 observation files.
- **Fix:** burned cells within ACTIVE_BUFFER = 2 state cells (750 m) of a cell hot in the 6 h before issue keep their fuel. Only burned cells farther from recent heat become non-burnable. At Aug 4 12Z: 367 hot cells, and 2,360 burned cells made non-burnable.

### 7. Can weather corrections replace the spread multiplier? (diagnosis, first leak-free version)
- **Sweep:** at spread ×1.0, wind ×0.5, ×0.7 or ×1.0, against dead fuel moisture +0, +3 or +6 percentage points. Four 12Z issues, pooled CSI within each 24 h horizon. These used the flawed start of entry 6, so absolute scores are low and only the ranking means anything.
- **Result:**
  - Wind ×0.5 with moisture +6 ties spread ×0.1 (pooled CSI 0.090 each), ahead of ×0.05 (0.077) and the uncorrected run (0.057).
  - Wetter beats drier at every wind tried, and lower wind beats higher wind at every moisture.
  - So about half the wind with dead fuels ~6 points wetter (1-h ≈ 8–10% instead of 2.5–4.5%) does what the arbitrary ×0.1 does.
- **Interpretation:** the slowdown may be physical rather than arbitrary:
  - HRRR's 20-ft wind may be too strong over this terrain.
  - The Simard EMC estimate is the equilibrium moisture of the air at 2 m, while real 1-h fuels lag, are shaded, and recover overnight.
  - These are hypotheses, not yet tested against a weather station.

### 8. Model B (updated at a satellite pass) against model A, first result
- **Setup:** four 24 h forecast windows from 12Z on Aug 2–5, all with the entry 6 fix (leak-free start, 750 m buffer).
- **Model A:** plain ELMFIRE from 12Z. Its spread multiplier is chosen by leaving one window out: best pooled CSI over the other three windows' full horizons.
- **Update time:** the first overpass after issue + 1 h of data latency, rounded up to the hour. That is 21Z on every day (first passes 19:18–19:54Z).
- **Model B:** a new ELMFIRE run at the update time, from the burning edges and burned area known then: hot cells of passes in the previous 6 h, plus the 12Z FEDS perimeter. Same HRRR 12Z run, from forecast hour 9.
- **Scored on:** only the overpasses after the update and within A's horizon, 3–4 per window and 14 in all. Mostly night passes (Aug 3–6, 08–10Z) plus late afternoon passes. Pooled CSI = Σhits / Σ(hits + misses + false alarms).
- **A's spread multiplier:** members 0.01, 0.02, 0.03, 0.05, 0.1, 0.2 and 0.35 (LH 90%). The optimum is now inside the range: pooled CSI over full horizons is 0.263 at ×0.02, 0.257 at ×0.03, 0.195 at ×0.01 and 0.172 at ×0.35. Leaving one window out chooses ×0.02 for every window.
- **Buffer width:** at ×0.1, 1 cell gives 0.243, 2 cells 0.222 and 3 cells 0.219. Not re-tuned.

Results on the 14 passes after the update:

| Run | Aug 2 | Aug 3 | Aug 4 | Aug 5 | Pooled CSI | Hits / misses / false alarms |
|---|---|---|---|---|---|---|
| A (×0.02, issued 12Z) | 0.255 | 0.096 | 0.341 | 0.325 | 0.255 | 1197 / 2031 / 1475 |
| **B: restart at 21Z, A's setting** | 0.249 | 0.209 | 0.430 | 0.413 | **0.305** | 1187 / 2041 / 666 |
| B: restart and re-pick the setting from passes in (issue, update] | 0.249 | 0.104 | 0.272 | 0.413 | 0.261 | |
| No growth from the 21Z state | 0.122 | 0.000 | 0.118 | 0.000 | 0.079 | 259 / 2969 / 58 |

- **The gain is from the state update, not the parameters:**
  - Restarting from the latest burning edges cuts false alarms by 55% (1,475 → 666) at the same hits.
  - Re-picking the multiplier from one afternoon pass is noisy: it chose ×0.01 on Aug 3 and 4 and lost most of the gain.
- **Honesty notes:**
  - The restart-only variant was chosen after seeing both. Both are reported.
  - n = 14 passes, one fire, so this is a case study.
  - The earlier B run with members ×0.03–0.35 only (before ×0.01–0.02 were added) gave B 0.343 against A 0.265. Its multipliers were all the slowest available, which motivated adding the slower ones.
- **Remaining biases:**
  - Both A and B miss ~2,000 observed hot cells, mostly on night passes where the observed heat is smouldering in the interior, which a front-only spread model doesn't produce.
  - The no-growth baseline uses the state raster's guessed arrivals (a slight look-ahead), which makes it stronger, not weaker.
  - Cloud and smoke aren't yet accounted for: predicted fire under cloud counts as a false alarm (entry 9).

### 9. Cloud-masked scoring from the VIIRS fire mask
- **Change:** scores now leave out cells the satellite couldn't see on that pass. A predicted fire under cloud is neither a hit nor a false alarm.
- **Where the mask comes from:**
  - The VIIRS active fire product's per-pixel fire mask (0 not processed, 1 bow-tie deleted, 2 glint, 3 water, 4 cloud, 5 land, 6 unclassified, 7–9 fire), placed with the matching 03IMG geolocation granule. The fire product geolocates only its fire pixels.
  - A 375 m cell is obscured on a pass if it held pixels and none was clear (no 3, 5 or 7–9). A cell held only by bow-tie-deleted pixels doesn't count.
  - Scripts: `scripts/obscured_cells.py`, then `heat_frames.py`.
- **A shortcut that failed:** geolocating the mask by fitting line/sample → lat/lon to the fire pixels, either across the granule (2–35 km error) or locally (0.1–5 km), is not accurate enough for 375 m cells. The real geolocation granules are needed: 33 for this fire, 5.3 GB.
- **Over Widemouth 2:** Aug 3–5 were nearly clear. Aug 2 afternoon passes had 4–9% of observed cells obscured, Aug 6 afternoon up to 20%. Each pass uses only the granule that held the fire, so cells in a neighbouring granule stay in the score (conservative).
- **Effect:** small. On the 14 passes after B's update, 14 of A's and 16 of B's predicted hot cells fell under cloud.
  - Pooled CSI: A 0.255 (unchanged), B 0.306 (0.305 unmasked).
  - A's full-horizon pooled CSI by multiplier rises slightly, and ×0.02 stays best (0.268).
  - The A < B result is not a cloud artifact on this fire. Smoke isn't flagged as cloud by the mask, so smoke-obscured fire is still not accounted for.

### 10. MODIS/VIIRS harmonization, first fit
- **Question per 0.1° cell-day:** would VIIRS S-NPP (VNP14A1) have detected fire, given what MODIS Terra + Aqua (MOD14A1 + MYD14A1) saw? The answer, `p_viirs`, puts 2000–2011 on VIIRS's footing (PLAN.md M7, `scripts/harmonize.py`).
- **Label:** VIIRS saw ≥ 1 fire pixel in the cell that day. Only cell-days VIIRS saw clearly count, so cloud is never read as "no fire". `p_viirs` is therefore conditional on a clear VIIRS look.
- **Features (MODIS only):**
  - fire pixels, nominal/high-confidence fire pixels, summed MaxFRP and clear looks;
  - fire and FRP summed over the 3×3 cells;
  - fire the day before and the day after, and their 3×3 sums;
  - days since MODIS fire within the 3×3 (capped at 30);
  - MODIS-clear flag, month, latitude and longitude.
  - `elev` adds elevation and roughness. `all` adds gridMET wind, u, v, VPD, ERC, FM100 and precipitation.
  - "Next day" features need the day after, so this is a retrospective record, not a real-time one. Without them (previous day only), 2013 held-out log loss was 0.00399 vs 0.00414 on a 3-year sample, so they aren't what carries the skill.
- **Model:** boosted trees (HistGradientBoosting). Kept: every cell-day with MODIS or VIIRS fire within one cell and one day, plus 1% of the rest, weighted ×100.
- **Evaluation:** every third overlap year is held out whole. Two baselines:
  - MODIS fire as-is (p = 1 if MODIS saw fire);
  - per-month logistic rescaling of log(1 + MODIS fire pixels) plus the clear flag.
- **Bugs fixed before the first run:**
  - The original settings (rate 0.08, 63 leaves, early stopping) diverged on a 0.1%-positive problem: 10 trees, held-out AUC 0.52 (base) / 0.89 (elev), and elev expected 75,872 fire cell-days against 43,799.
  - Rate 0.03 with L2 = 1 ran, but gave p ≈ 0.99 where VIIRS saw fire 71–76% of the time, in the training years as well. Newton steps from p ≈ 0.001 overshoot.
  - Fixed with L2 = 50, 600 trees and no early stopping. These settings were chosen on 2017–2018 as validation, with 2012/14/15/20/21 as training (no test year used).
  - `apply` built a 56 M × 15 float32 matrix per year (~3.5 GB). It now predicts 16 days at a time.
  - `apply` now writes annual totals both over all cell-days and over clear looks only. Its `observed` field (0 none, 1 MODIS-clear, 2 VIIRS-clear) was right.
  - The fit now saves the held-out model (`model_holdout.pkl`) before refitting on all years for `apply`.
  - The 3×3 sum replaced `uniform_filter` with exact shifted sums. On checking, `uniform_filter` had no residue on these data, so this was a no-op.

Held-out results, 13 overlap years 2012–2024: train on 9 years, test on 2013, 2016, 2019 and 2022 (sampled cell-days, weighted back up; observed 183,677 VIIRS fire cell-days):

| Model | Brier | Log loss | AUC | Expected fire cell-days |
|---|---|---|---|---|
| MODIS fire as-is | 0.001255 | 0.01733 | 0.739 | 235,121 |
| MODIS rescaled (logistic) | 0.000809 | 0.00543 | 0.783 | 180,007 |
| Harmonized, base | 0.000709 | 0.00393 | 0.961 | 179,844 |
| Harmonized, elev | 0.000707 | 0.00389 | 0.963 | 179,667 |
| Harmonized, all (weather) | 0.000707 | 0.00386 | 0.966 | 178,762 |

- **First fit, 3 years** (train 2012 + 2014, test 2013, final settings; observed 43,799):
  - rescaled: Brier 0.000802, log loss 0.00546, AUC 0.772, expected 47,263;
  - base: 0.000671, 0.0037, 0.961, 43,771;
  - elev: 0.000669, 0.0037, 0.964, 43,723;
  - all: 0.000670, 0.0037, 0.965, 42,900.
- **Reliability (13-year base, held out; mean p → observed rate per bin):** 0.145→0.142, 0.249→0.239, 0.349→0.349, 0.447→0.455, 0.546→0.560, 0.647→0.662, 0.747→0.774, 0.845→0.864, 0.963→0.960. Calibrated.
  - The rescaling baseline is not: 0.976→0.704 and 0.168→0.363.
  - MODIS as-is: a MODIS fire cell-day is a VIIRS fire cell-day only 37% of the time.
- **Annual totals of held-out years (base vs observed):**
  - 2013: 43,877 vs 43,799.
  - 2016: 49,435 vs 49,729.
  - 2019: 41,972 vs 41,912.
  - 2022: 44,558 vs 48,237 (−7.6%). The rescaling gives 44,494, so 2022 had more VIIRS-only fire than MODIS implies.
- **Where the skill comes from** (2013 held out, 3-year sample, trees with the same settings):

  | Features | Log loss | AUC |
  |---|---|---|
  | fire, month, clear flag (a flexible rescaling) | 0.00513 | 0.767 |
  | + same-cell FRP and confidence | 0.00477 | 0.852 |
  | + lat/lon | 0.00421 | 0.936 |
  | + previous day | 0.00399 | 0.952 |

  Location is the largest single gain: VIIRS-only small fires (agricultural burning, the Southeast) recur in the same places.
- **Small fires (VIIRS fire, no MODIS fire in the cell; 2013 held out, full grid):**
  - 22,861 such cell-days among 48.8 M. The model puts 22,625 expected fire cell-days on MODIS-no-fire cells in total, so the count is right, but only 407 (1.8%) lands on the actual cells.
  - Ranking: AUC 0.92. The top-N cells hold 8% of the hits, the top-10N 27%.
  - So small fires are recovered as a calibrated, spread-out probability in the right regions and seasons, not as located detections. Daily maps of `p_viirs` without MODIS fire are a smeared likelihood. Totals over regions and months are what is trustworthy.
  - Where MODIS saw fire in an adjacent cell or day, it recovers 8,913 expected against 9,247 observed. The rescaling gets 527.
- **Elevation and weather:** each helps by under 1% of log loss on held-out years (13-year: 0.00393 → 0.00389 → 0.00386).
  - Weather is not learning a strong fire-weather signal where MODIS saw nothing. In the "no MODIS fire near" stratum (2013 held out), the expected count with weather is 13,328 vs 13,760 without (observed 13,614). corr(log p, ERC) is −0.04 to −0.09 for all sets.
  - By ERC class, weather moves expectations towards observed (ERC 0–20: elev 2,135, all 1,388, observed 1,375).
  - Even so, a harmonized sensor record shouldn't depend on weather, and the gain is tiny. **Ship base.**
- **Seam at 2012** (base, 13-year model; expected fire cell-days on MODIS-clear cell-days against raw MODIS fire cell-days):

  | Year | 2003 | 2005 | 2007 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 |
  |---|---|---|---|---|---|---|---|---|---|
  | Harmonized (expected) | 47,779 | 51,429 | 54,616 | 45,046 | 48,549 | 58,000 | 54,159 | 44,377 | 44,535 |
  | Raw MODIS | 61,154 | 68,754 | 71,628 | 58,313 | 63,664 | 74,565 | 69,070 | 56,033 | 57,233 |
  | Observed VIIRS (clear looks) | | | | | | | 50,294 | 43,799 | 44,443 |

  - On VIIRS-clear cell-days the expected counts are 51,164 (2012), 44,165 (2013) and 44,227 (2014). These overlap years are in the model's training data (in-sample).
  - Harmonized / raw MODIS is 0.75–0.80 in every year from 2003 to 2013, so there is no step at 2012 by construction. At annual national scale the harmonized series is nearly a constant rescaling of MODIS fire cell-days (about ×0.78); the model's value is in where and when, not the annual total.
  - Raw MODIS overstates VIIRS fire cell-days by ~27% in every year, because MODIS fire pixels smear across 0.1° cells (below).
- **Rim Fire check: why MODIS has more fire pixels than VIIRS in big fires.**
  - At col 52, row 121 on 2013-08-28: Aqua 51 fire pixels and 20.4 GW summed MaxFRP, Terra 55, VIIRS 39 and 8.4 GW.
  - Nationally per fire cell-day: MODIS 3.4–3.6 pixels, VIIRS 2.0. Per fire pixel: MODIS 77–88 MW, VIIRS 49 MW.
  - Not a gridding bug, as far as checked: the clear counts agree (114 per cell for every product), and the 0.1° cells hold up to 132 pixels (144·cos lat).
  - The likely cause is the L3 gridding of the products. MOD14A1 maps each swath pixel, which grows off-nadir to about 2 × 5 km, onto every 1 km grid cell it covers, so one large hot pixel paints several cells. Each of those cells also carries the same MaxFRP, so summed MaxFRP double counts.
  - VIIRS pixels grow much less across the scan.
  - VNP14A1 C2 may come from the 750 m M-band fire product rather than 375 m. Its InputPointer is VNP14GD/VNP14GN, which needs checking against the user guide. docs/DATASETS.md says "from 375 m".
  - So "fire pixels" and summed FRP are not comparable across sensors for large fires. Fire cell-days (presence) are. That is why the label is presence, not counts.
- **Caveats:**
  - Each year is built separately, so "previous day" and "days since fire" restart on Jan 1.
  - 2012 VIIRS starts on Jan 19.
  - The weather sets used gridMET for all years.
  - `p_viirs` sums over every cell-day include cloudy ones, where VIIRS would have counted nothing. Use the clear-look sums for comparisons.
  - VJ114A1 (NOAA-20) is gridded but unused. The model targets S-NPP only.
  - VNP14A1 2025–2026 were gridded after these fits and are not used yet. The model for `apply` is refitted on all of 2012–2024; the held-out scores come from the fit without 2013, 2016, 2019 and 2022.


### 11. National next-day fire activity model
- **Question:** for each 0.1° cell-day t in the lower 48, will VIIRS S-NPP (VNP14A1) see fire in the cell on day t+1?
  - Only cell-days S-NPP sees clearly on t+1 (and land cells) count. Cloud is not "no fire", so the probability assumes S-NPP gets a clear look on t+1.
  - **New-activity sub-target:** the same label, restricted to cells with no fire from any sensor (S-NPP, NOAA-20, Terra, Aqua) in their 3×3 neighbourhood on days t-2..t. That is spread into new cells, or new ignitions.
  - 57% of positives are new activity: most VIIRS fire cell-days at this scale are fires that last a single day, such as agricultural or prescribed burns.
  - Persistence is weak. Of cells with VIIRS fire on t, 13% have fire on t+1; for cells with 10 or more fire pixels on t, it's 69%.
- **Script:** `scripts/activity_model.py` (`build`, then `train`). Outputs are in `data/harmonize/activity/` (`results.md`, `results.json`, models, test predictions).
- **Data:**
  - VNP14A1 2012–2024 (2025–26 weren't gridded yet), VJ114A1 2018–2024, MOD14A1 and MYD14A1 for the same years.
  - gridMET weather, elevation.npz, and fuel.npz (7 fuel-group fractions, canopy cc/ch/cbh/cbd, FBFM40 mode, valid fraction).
- **Features (91):**
  - **Hotspots:** each sensor's fire pixels, FRP and clear looks on t, t-1 and t-2 (NaN before the sensor existed). VIIRS and MODIS fire summed over the 3×3 and 5×5 on each of those days. Days since any sensor saw fire in the 3×3.
  - **Weather:** gridMET on t and t+1. Upwind-neighbour fire (fire in the 8 neighbours, weighted by the cosine of the wind direction).
  - **Static and calendar:** elevation, fuel, day of year, month, lat/lon.
  - **Weather on t+1 is perfect-forecast weather:** the observed gridMET stands in for a next-day forecast, so those rows overstate what an operational model, which would use a forecast, can do. The "day-t weather only" row has no look-ahead.
- **Sampling and weights:**
  - Every clear cell-day with fire from any sensor in its 5×5 on t-2..t, or with a positive label, plus 0.5% of the rest, weighted ×200.
  - For fitting only, 30% of the near-fire negatives are kept, weighted ×1/0.3. Test rows are never thinned.
  - Metrics are weighted, so they estimate the whole population of clear land cell-days.
- **Split by whole years:**
  - Train: 2012–15, 2017, 2019, 2021, 2022, 2024 (8.8M rows).
  - 2018 is used for early stopping only.
  - **Test, held out: 2016, 2020, 2023** (9.35M rows).
  - Every number below is on the held-out test years. The feature-set choices (which ablation rows to read as "best") were made after seeing them.
- **Model:** LightGBM (63 leaves, learning rate 0.05, early stopping on validation log loss). Baselines are mapped to probabilities by their training-year frequencies.

Held-out test years. AP = average precision; "new" = new-activity cell-days (base rate 0.00084).

| Model | AUC | AP | Brier | AUC new | AP new |
|---|---|---|---|---|---|
| Persistence (VIIRS fire on t) | 0.585 | 0.024 | 0.001493 | 0.500 | 0.0008 |
| Persistence + neighbourhood | 0.746 | 0.028 | 0.001492 | 0.552 | 0.0013 |
| Logistic regression, all features | 0.881 | 0.105 | 0.001441 | 0.816 | 0.0060 |
| LightGBM: hotspots (+ calendar, lat/lon) | 0.897 | 0.111 | 0.001436 | 0.853 | 0.0095 |
| + weather t | 0.902 | 0.117 | 0.001432 | 0.861 | 0.0127 |
| + weather t+1 (perfect forecast) | 0.910 | 0.126 | 0.001425 | 0.872 | 0.0143 |
| + elevation | 0.904 | 0.118 | 0.001438 | 0.875 | 0.0136 |
| **+ fuel (all features)** | **0.919** | **0.132** | 0.001420 | **0.887** | **0.0179** |
| All, day-t weather only (no look-ahead) | 0.911 | 0.124 | 0.001429 | 0.879 | 0.0169 |
| LightGBM fitted on new-activity rows only | | | | 0.885 | 0.0161 |

- **AP for the full model by test year:** 2016 0.106, 2020 0.185, 2023 0.098 (persistence: 0.019, 0.037, 0.017). It beats persistence in every year.
- **It beats persistence about 5 times over on AP.** On new activity, persistence can't predict at all by definition, and the model's AP is about 21 times the base rate.
  - Absolute skill on new activity is still low. At P ≥ 0.2, new-activity precision is 0.25 but recall is 0.7%. At P ≥ 0.05, precision is 0.08 and recall 3.4%.
- **The operational-style model already gets most of the gain.**
  - The all-features model with day-t weather only reaches AP 0.124 and new AP 0.0169.
  - Perfect-forecast t+1 weather adds +0.008 AP and +0.001 new AP on top of it.
- **Calibration:** good below P = 0.2. Above it the model is overconfident: predicted 0.38, 0.58 and 0.80 against observed 0.29, 0.42 and 0.48.
- **Permutation importance** (full model, 600k test rows, drop in AP when a group is shuffled; all / new):
  - S-NPP cell history (t..t-2): 0.091 / 0.013. Its FRP on t alone: 0.083.
  - Weather t+1: 0.066 / 0.008, mostly ERC and VPD.
  - Elevation: 0.041 / 0.008.
  - Fuel: 0.036 / 0.013.
  - Days since fire: 0.021 / 0.009.
  - Lat/lon: 0.014 / 0.012.
  - Day of year: 0.014 / 0.007.
  - VIIRS neighbourhood: 0.015 / 0.001.
  - NOAA-20: 0.011 / 0.004.
  - Weather t: 0.007 / 0.003. It overlaps with t+1.
  - MODIS Terra and Aqua (cell and neighbourhood): 0.002–0.006 / ~0. MODIS adds almost nothing once VIIRS is in.
  - Upwind fire: ~0.
- **Caveats:**
  - One fit (one seed) per row. The step from + weather t+1 to + elevation went down (0.126 → 0.118), which is within what I'd expect from fit-to-fit variation plus location memorisation. Read differences under ~0.01 AP as noise. The fuel gain (+0.014 AP, +0.004 new AP over + elevation) is larger.
  - Static features (elevation, fuel, lat/lon) partly act as "where fires usually happen" priors, not physics.
  - The hyperparameters are not tuned.
  - Upwind fire has no measurable value at 0.1° daily. Spread across a 10 km cell boundary in a day is rare compared with new single-day fires.
- **GPU / Tillicum:** not prepared and not recommended. The trees get most of the signal, logistic regression gets 80% of the tree's AP, and the hand-made spatial features (neighbourhood, upwind) add little. A patch CNN would mostly re-learn those same features. The remaining error is dominated by new small fires that these layers can't foresee.

### 11a. Many-fire ELMFIRE pilot (in-sample; the full ensemble is shelved)
- **Fire catalog** (`scripts/fire_catalog.py`, `data/training/catalog.csv`):
  - Large multi-day events 2014–2025 from VIIRS S-NPP fire cell-days on the 0.1° grid: touching cells, gaps up to 2 days.
  - Persistent industrial/agricultural heat removed first: cells burning in ≥ 20 weeks overall or ≥ 8 weeks in one year.
  - An event needs ≥ 4 fire days, ≥ 20 cell-days, a peak day of ≥ 30 pixels, and < 50% non-burnable fuel.
  - Result: 365 events, 342 in the US. 109 US events in 2021–2024 form the evaluation set of docs/COMPARISON.md.
  - It finds the known large fires (Camp, Carr, August Complex, Creek, Dixie, Caldor, Bootleg, Hermits Peak, Smokehouse Creek, Park). Cameron Peak 2020 is split in two, and York 2023 is missed.
- **Per-fire pipeline:** `scripts/build_fire_case.py` (VIIRS 375 m granules, observations, LANDFIRE, HRRR 12Z). `fire_observations.py` now falls back to the FEDS archive collection (2018–2021), else to detections only.
- **Spatial spread multipliers:** `elmfire_case.py` gains per-fuel-group multipliers (`ADJ_GR`, `ADJ_SH`, `ADJ_TIMBER`) and a wind term (`ADJ_WIND_EXP`, `ADJ_WIND_REF`). Existing cases still build byte-identically.
- **Pilot:** 330 runs on three fires (OR timber litter 2020-040, AZ grass 2021-038, CA shrub 2021-031), 3 issue times each, 35–41 settings per issue. In-sample, no cloud masks.
  - **Best uniform multiplier:** 0.5–1.0 in 8 of 9 issues. Best pooled CSI 0.43 / 0.29 / 0.27. No growth scores 0.
  - **Damping wind helps:** damping the spread in windy cells beat amplifying it on 2 of 3 fires, consistent with entry 7's suspicion that HRRR wind is too strong.
  - **Fuel groups:** raising all groups together was best. On the shrub fire, lowering shrub or timber cost more than lowering grass.
- **Open question:** these best multipliers are 10–50x Widemouth's 0.02–0.05. Widemouth used NOAA-21, its fire band and FEDS live perimeters; the pilot used S-NPP and NOAA-20 detections only. So the gap may come from the pipeline rather than fuel or weather. Running Widemouth through `build_fire_case.py` would settle it.
- **Status:** the full-scale run was estimated at about 63k runs, roughly $60–120 of Tillicum time. It was not run: the user chose to use Tillicum for training on data, not for ELMFIRE prediction runs.

### 12. Raw versus harmonized next-day activity comparison (2026-11-14, resumed)
- Recovered Claude's interrupted experiment: five arms (raw-pre, harm-pre,
  raw-all, harm-all, viirs-only), training 2003–2011 and/or 2012–2019;
  validation 2020, evaluation 2021–2024. Strict harmonization was fitted
  on 2012–2020 and applied to 2003–2011. See docs/COMPARISON.md.
- Nine U-Net seed runs completed on Tillicum (471814); six harmonized runs
  await their newly completed inputs. Same settings for every arm: seeds
  0/1/2, 16 epochs, 500 steps/epoch, batch 128, patience 16. Mean of the
  three calibrated probabilities; threshold selected on 2020 only.
- Fixed ensemble CSI threshold selection to include all equal probabilities
  and select on the stored float16 probabilities. Reject missing seeds,
  mismatched dates/arms, invalid shapes, and nonfinite/out-of-range values.
  A tied-probability regression check passed (CSI 2/3).
- Caveats: prior Claude notes inspected first-round test results before
  choosing the three-seed second round. Thus test years were excluded from
  fitting, but this is exploratory evaluation, not an untouched confirmatory
  test. Weather on t+1 is observed gridMET (perfect-forecast assumption).
  New activity in this comparison means no S-NPP fire in the 3×3 on t−2..t,
  not absence across all sensors. This predicts coarse daily activity,
  not a fire perimeter. Results are pending; no superiority claim yet.

### 12a. First daily GBM export (2026-11-14)
- Exported all five trained arms for target 2026-08-02 using S-NPP inputs
  through 2026-08-01, with the same 44 feature names/order and float16 input
  representation as training. No refitting. Script: scripts/compare_day.py.
- Output: data/compare/daily/2026-08-02/{predictions.npz,index.json,gbm_*.png}.
  Grid 260×590 at 0.1°, 84,722 land cells. Checked feature order, input-day
  coverage, finite weather, and finite probabilities in [0,1].
- Retrospective activity probabilities conditional on clear S-NPP viewing,
  not a perimeter or an operational forecast: observed Aug 2 gridMET is an
  input. PNG green/blue channels are zero (no observed truth exported),
  red is probability×255, alpha is land. Metadata includes model hashes.

### 12b. GitHub daily prediction sample (2026-11-14)
- Packaged August 2, 2026 in data/samples/predictions using the comparison
  RGBA schema and model_arm/YYYY-MM-DD.png paths. R is float16 probability
  quantized to 8 bits; G/B now include observed target-day S-NPP fire/clear
  flags for retrospective evaluation only. A is land.
- Verified PNG round trips for all five arms (590×260); 82,757 clear land
  cells and 155 observed fire cells. Metadata records model hashes,
  thresholds, input/target dates, grid and the perfect-weather caveat.

### 12c. Completed U-Net comparison (2026-11-14)
- All 15 seed runs succeeded; final six were Slurm job 472421, 8m22s–9m24s
  each. Total recorded Hyak usage $2.25 including earlier setup/pilot jobs.
- Three-seed averaged predictions evaluated on 2021–2024, clear S-NPP land
  cell-days (168,343 positives):

| Arm | AP | AUC | CSI at 2020 threshold |
|---|---|---|---|
| raw-pre | 0.1343 | 0.9137 | 0.1045 |
| harm-pre | 0.0939 | 0.8703 | 0.0871 |
| raw-all | 0.1391 | 0.9181 | 0.1112 |
| harm-all | 0.1376 | 0.9179 | 0.1098 |
| viirs-only | 0.1396 | 0.9175 | 0.1123 |

- This experiment does not show a benefit from harmonization. The pre-only
  harmonized arm scores lower; combined arms and VIIRS-only are close.
  No significance claim: uncertainty across fires/seeds is not estimated.
- Full results and 14-fire visual comparisons: data/compare/results/unet.*
  and data/compare/figures/unet/. Earlier entry 12 caveats apply, especially
  exploratory test inspection and observed target-day weather.

### 12d. Investigation of harmonized-only degradation (2026-11-14)
- Saved-model/sample diagnostics, no retraining: harm-pre GBM has one tree
  (raw-pre 406); on sampled 2020 validation data it emits six probabilities,
  with 99.8489% of inverse-weighted cells at 0.00144317.
- Cached 2009 harm fire_0 is fractional on 100% of weighted rows; raw 2009
  and VIIRS 2020 inputs are binary. Representation mismatch is a leading
  hypothesis, not yet isolated by a controlled experiment.
- Found temporal look-ahead: harmonizer next/next3 uses MODIS t+1, so
  harmonized p(t) training inputs are retrospective. This compromises the
  interpretation as a causal forecasting comparison despite year holdouts.
- U-Net label>0.5 positive centres: harm-pre 137,992 vs raw-pre 520,593 over
  the same 246,752,966 masked cells. Inputs, targets and sampling all change.
- Detailed evidence and proposed controlled tests: docs/COMPARISON_DIAGNOSIS.md.
  Keep the current results exploratory; do not conclude harmonization itself
  is ineffective from these confounded arms.

### 12e. Controlled causal summer pilot started (2026-11-14)
- scripts/compare_controlled.py isolates inputs: raw MODIS, causal harmonized
  MODIS, and VIIRS reference; all predict the same binary next-day VIIRS
  labels on identical sampled rows, with identical weights and downstream
  training settings. A mismatched harm-model/VIIRS-input diagnostic is added.
- Harmonizer fitted on 2012–2014 only, dropping next/next3. Uses LightGBM
  binary loss, 300 trees, rate .03, 31 leaves, L2=50; this is a new diagnostic
  harmonizer, not the original sklearn model. Predictor train years
  2015/2017/2019, validation 2020, July–August only with 30-day history.
  Disjoint stages avoid fitted harmonizer labels leaking into predictor
  training. No 2021–2024 reads. Confirmed complete calendar alignment for
  all 21 satellite input files.
- Population: land with MODIS and VIIRS clear on t, VIIRS clear on t+1.
  Sampling: keep near-fire/positive rows plus 1% background, weighted ×100;
  same rows for every arm. Weather t only. No soft predictor labels or
  arm-specific sampling. Each arm has max 600 trees; early stop on 2020
  log loss, patience 50, saving validation AP and loss curves.
- This narrower seasonal/common-clear population and changed harmonizer
  cannot be directly compared numerically with the earlier national scores.
  Results isolated under data/compare/controlled; existing models untouched.

### 12f. Controlled summer pilot results (2026-11-14; validation only)
- Finished locally, no Hyak spend. 1,469,529 shared predictor training rows;
  505,033 shared validation rows, 6,549 positives. All arms use the same
  inverse-sampling weights. Future-perturbation test passed: changing MODIS
  at t+1 does not change selected causal features through t, while the
  original next feature changes. Existing published models were untouched.

| Inputs | AP | AUC | Log loss | Selected trees |
|---|---|---|---|---|
| raw MODIS | 0.1401 | 0.8224 | 0.009747 | 131 |
| causal harmonized MODIS | 0.1459 | 0.8271 | 0.010314 | 122 |
| harm model given binary VIIRS | 0.1520 | 0.8099 | 0.010621 | same harm model |
| VIIRS reference | 0.1617 | 0.8545 | 0.009377 | 165 |

- Harmonization raises AP by 0.00584 (~4.2% relative) and slightly raises
  AUC, but worsens log loss. No uncertainty estimate or significance claim.
  Harm no longer collapses. These are validation diagnostics on a narrower
  population, not comparable directly to the old national test AP.
- Contrary to the initial leading hypothesis, binary VIIRS input substitution
  does not lower AP here; it lowers AUC and worsens log loss. Representation
  mismatch alone is insufficient to explain the original collapse. Soft
  targets, sampling changes, temporal look-ahead, and fitting choices remain
  candidate causes; this pilot changed several together and cannot identify
  the individual cause.
- Learning curves: validation AP peaks very early (raw round 3, harm round 1,
  VIIRS round 1), whereas log-loss selection picks rounds 131/122/165.
  Choice of ranking versus probability-quality objective matters. Preserve
  current selection rule; do not pick new models from these results silently.
- Artifacts: data/compare/controlled/results.{json,md} and script
  scripts/compare_controlled.py. No 2021–2024 evaluation was performed.

### 13. Return to sub-daily ELMFIRE perimeter forecasting (2026-11-14)
- User prioritized perimeter spread forecasts over coarse daily activity.
  Re-ran Widemouth Aug 2 12Z for 24 h locally with existing ADJ=.02,
  LH_MOISTURE_CONTENT=90, observed active edges, LANDFIRE and HRRR forecast
  weather. New directory perimeter-0802/adj0.02. Arrival times reproduce
  a3-0802/adj0.02 bit-for-bit; no new tuning or training.
- New scripts/elmfire_perimeters.py exports cumulative polygons at +0/6/12/24 h
  on the native 37.5 m grid, retaining disconnected components and holes.
  Initial footprint is rebuilt from hotspots and the latest FEDS polygon
  available at issue, not interpolated state arrival times. Fixed the existing
  growth-band exporter to use that same reconstruction for OBSERVED runs.
- Cumulative acres: 74,988.76 / 75,336.60 / 75,779.65 / 76,583.05;
  growth from issue: 0 / 347.84 / 790.89 / 1,594.29. Includes disconnected
  hotspots; these figures are not just the UI's front-only growth.
- Checked all polygons valid, nested across horizons, and projected area
  equal to raster cell count; fresh and old arrival rasters exactly match.
  Public artifacts: earth/public/data/perimeters/, existing ops growth bands
  refreshed under earth/public/data/forecasts/.
- Caveats: deterministic case-study forecast, no uncertainty band; 37.5 m
  computation is not 37.5 m accuracy. Coarser satellite-derived initialization,
  large fitted spread reduction, and no suppression model limit interpretation.

### 14. August 2 map-wide Hyak perimeter batch (2026-11-14)
- User authorized parallel ELMFIRE work on Hyak and confirmed current Aug 2
  fires first; 342 historical catalog events and older MODIS-era fires later.
- Scope: 76 distinct FEDS IDs from the 00Z/12Z map snapshots. Fixed 12Z issue,
  24 h forecasts. Added --issue (no future-based date selection) and explicit
  FEDS ID matching; use locally archived FEDS snapshots for this batch.
- New worker scripts/perimeter_batch.py and hyak/perimeter_batch.slurm build
  inputs, run 10 sensitivity members, score later available perimeters, and
  export +6/+12/+24 h member-agreement envelopes. Settings and data caveats in
  data/perimeter_batch/README.md. This is an uncalibrated sensitivity study.
- Initial detections associated within 3 km of the issue-known FEDS outline;
  future frames do not influence initialization. No active detections or
  incomplete/truncated domains are flagged instead of inventing predictions.
- Corrected shared-granule download race with per-file filesystem locks.
  Reuse available geolocation for cloud flags; not all fires have cloud masks.
- Metric tests passed: identical perimeters IoU=1 and boundary error=0;
  one-cell displacement yields nonzero error <=37.5 m at p95; no-growth
  versus no-growth has undefined growth IoU rather than fabricated skill.
- Budget: 76 tasks ×45min ×$0.90/h = $51.30 scheduled ceiling, four tasks
  concurrently after Widemouth integration check. No automatic retries.
- Submitted integration 473163_54 and dependent remaining array 473166
  (`0-53,55-75%4`, afterok:473163). Integration failure cancels the dependent
  batch. Site banner reports 55 tasks for this disjoint range; actual requested
  range contains 75. Retain the conservative 76-task $51.30 total ceiling.

### 17. Self-calibration from the fire's recent progression (Widemouth test) (2026-11-14; single case)
- User-approved idea: correct spread per direction from how the model did over the fire's last 12-24 h.
  New scripts/selfcal_adj.py: hindcast ELMFIRE (physics3 inputs, ADJ=1, INIT=feds) from the FEDS perimeter at
  T-24 h, else T-12 h, to T, with HRRR sub-hourly stitched from the hourly runs in the window (f00 + 15/30/45 min
  leads); compare with observed growth (FEDS perimeters in the window + VIIRS cells, cut at T); per 16 bearing
  sectors r = (obs p90 advance + 187.5 m)/(model p90 advance + 187.5 m), clamped [0.1, 5], smoothed, blended to
  the fire-wide median with exp(-d/3 km). elmfire_case.py: ADJ_FILE=path multiplies the spread raster (default
  off; earlier runs unchanged). Only data available at T is used.
- Widemouth 66510, T = 2026-08-02 12Z: no FEDS at T-24 h, used T-12 h (00Z, whole-edge start, no recent
  detections). Hindcast overshot: 42,459 vs 10,211 acres growth (area ratio 4.16), growth IoU 0.157.
  Sector r 0.13-1.55, median 0.35; >1 only N/NNE and S.
- +12 h vs FEDS Aug 3 00Z, growth IoU / whole IoU / area ratio / boundary mean m: selfcal 0.057 / 0.799 / 0.25
  / 715; physics3 adj1 0.082 / 0.701 / 1.29 / 1,071; no growth 0 / 0.814 / 0 / 743.
- Direction signal did persist (T->T+12 growth was NNE and S, where r > 1; none E/W where r was smallest), but
  neither forecast's detection-limited start spreads N or S, so a multiplier cannot add that growth; the global
  shrink trims false E/W growth. Not adopted; not added to the batch; no Hyak run.
- Caveats: one fire, one issue time; the hindcast start (whole edge) differs from the forecast start (active
  edges), inflating the overshoot; FEDS/VIIRS 375 m observations; constants (EPS, decay, sectors) untuned.
  Details: data/perimeter_batch/SELFCAL_NOTES.md.

### 18. Active front calibrated on burning-edge hotspots (4 fires) (2026-11-14)
- User-approved follow-up to entry 17 (the hindcast's direction was right but the detection-limited start could not
  grow from the edges that broke out). elmfire_case.py INIT=feds front rules (default unchanged): FRONT_KM=D
  (detections in the last ACTIVE_HOURS within D km of the edge), FRONT_RFILE+FRONT_R (edge cells with hindcast
  correction r >= R also burn), FRONT=whole. New scripts/front_calibrate.py: 10 rules (physics3 default d6_375m;
  H in {6,12,24} h x D in {0.75,1.5} km; d6_0.75 with r >= 0.8 / 1.0; whole edge). Per fire, past only: hindcast
  each rule T-12 h -> T from the FEDS perimeter at T-12 h with the forecast's start mode, score = CSI vs VIIRS
  cells in (T-12, T] outside the start perimeter (one 375 m cell tolerance, no cloud mask) + growth IoU vs FEDS T;
  r-rules use r from a (T-24, T-12] whole-edge hindcast (not eligible without FEDS at T-24 h). Then forecast 12 h.
- Fires: Widemouth 66510 (UT, 2026-08-02 12Z, physics3 inputs) and pilot fires with FEDS every 12 h and real growth:
  2021-038 AZ grass/timber, 2021-031 CA shrub, 2020-008 CA grass/shrub (older hourly HRRR inputs, not physics3).
- Chosen (past-only) / oracle (in-sample): Widemouth d6_375m (tie, every non-d24 rule falls back to whole edge at
  00Z) / d6_1.5; 2021-038 d6_0.75+r0.8 / d6_1.5; 2021-031 d6_0.75+r1.0 / d6_0.75+r0.8 (equal scores); 2020-008
  whole / whole.
- +12 h vs FEDS, mean of 4 fires, growth IoU / whole IoU / area ratio / boundary mean m: chosen 0.115 / 0.658 /
  1.95 / 2,237; physics3 front 0.066 / 0.659 / 1.37 / 2,270; whole edge 0.140 / 0.629 / 2.53 / 2,340; no growth
  0 / 0.778 / 0 / 770; oracle (in-sample) 0.145 / 0.663 / 2.08 / 2,245; fixed d6_1.5 0.129 / 0.660. Chosen beats
  the physics3 front on growth IoU on 3 fires (tie on Widemouth) at equal whole IoU; nothing beats no growth on
  whole IoU; 2020-008 overshoots (area ratio 3.4-5.4) with any front. Per-fire table: FRONT_NOTES.md.
- Not adopted as the default yet: a fixed wider front (d6_1.5) does as well as the calibration here.
- Caveats: 4 fires, one issue time each; few hotspot targets on Widemouth (4 / 29); on 2020-008 they are dominated
  by a separate complex outside the FEDS polygon; pilot weather differs from physics3; score weights untuned.
  Details: data/perimeter_batch/FRONT_NOTES.md; figures data/perimeter_batch/figures/front_*.png.

### 19. 2026-11-15 — Direction-aware edge training on Hyak (in progress)

- Continued Claude's edge-advance LightGBM experiment: raw-pre / harm-pre (2003–2011),
  raw-all / harm-all (plus VIIRS 2012–2019), and VIIRS-only. Validation is 2020;
  exploratory test is 2021–2024, already inspected in earlier experiments.
- Preserved original `data/edge` results. New isolated outputs: `data/edge_causal`.
  Rebuilt harmonized inputs with the existing controlled causal harmonizer fitted on
  2012–2014, excluding `next` and `next3`. Removed seven next-day observed weather
  features from all arms; retained day-t weather and historical neighbor features.
- Retained the original 0.35 harmonized presence threshold, soft training labels,
  arm-specific candidate selection, LightGBM hyperparameters and 2020 early stopping.
  These remain experimental choices; this is not an isolated test of harmonization alone.
- Five arms, seeds 0/1/2, 8 CPU threads each. Hyak job 476136 starts the nine controls;
  six harmonized runs automatically submit after the rebuilt samples are ready.
  Each task reserves one H200 allocation but LightGBM uses CPU, not GPU acceleration.
  30-minute limits give a maximum requested batch cost of $6.75. Live recorded user
  spend at submission was $12.97 / $250. No perimeter jobs were released.
- The predictor operates on 0.1-degree edge candidates. Mapping its weights to the
  ELMFIRE perimeter and checking three perimeter forecasts remain separate validation
  steps; these classifier scores are not perimeter accuracy or evidence of improvement.
- Availability caveats: evaluation candidates use next-day clear-sky label masks;
  day-t daily observed weather supports day-end hindcasts, not demonstrated morning
  forecasts. Removing look-ahead columns does not remove every observational bias.
- Update 00:54 PST: all nine controls completed (43–118 seconds, exit 0).
  Mean test AP over three seeds: raw-pre 0.03873, raw-all 0.04340,
  VIIRS-only 0.04172. All nine harmonized years rebuilt successfully;
  six harmonized tasks submitted as job 476177, initially pending priority.
- Update 00:54 PST: verified harmonized training actually running on Hyak.
  harm-all loads 5,182,878 training rows; harm-pre loads 2,246,572.
  First harm-pre seed fitted 108 trees; harm-all passed 400 iterations.
- Update 01:09 PST: all 15/15 runs and model artifacts verified complete; all
  six harmonized tasks exited 0. Pulled models and compact results locally.
  Three-seed mean exploratory test AP: harm-all 0.04407, raw-all 0.04340,
  VIIRS-only 0.04172, harm-pre 0.03152, raw-pre 0.03873.
  Harm-all exceeds raw-all by 0.00067 AP; this small classifier difference does
  not establish a perimeter improvement. Summary: data/edge_causal/comparison.md.

### 20. 2026-11-15 — Recent MODIS corroboration and learned ELMFIRE pilot
- Started causal MODIS-to-VIIRS corroboration over 2015–2026, using the fixed
  2012–2014 harmonizer on jointly clear sensor cell-days; support threshold 0.35.
  Reports both supported VIIRS detections and disagreements. MODIS absence is
  not grounds to reject VIIRS: lower sensitivity, clouds and overpass timing differ.
  Harmonized MODIS predicts VIIRS and is not independent ground truth. This daily
  archive experiment does not yet implement multiple timestamped overpass updates.
- Started three paired 12-hour ELMFIRE forecasts (2021-038, 2021-031, 2020-008).
  Three harm-all seeds predict from the previous complete UTC day's VIIRS history
  and weather, without future clear-sky candidate filtering. Map coarse candidate
  probabilities onto the fuel grid; spread multiplier p / mean validation CSI
  threshold clipped to [0.5,2], default 1 outside candidate coverage. This is an
  experimental transfer rule, not a calibrated fine-resolution spread probability.
  Existing FEDS initial perimeter and active-front rules remain the starting state.
  Results under data/edge_causal/elmfire; no forecast improvement claimed yet.
- Three paired pilots completed: growth IoU control -> weighted: 2021-038
  0.04355 -> 0.04348; 2021-031 0.07934 -> 0.07537; 2020-008
  0.06053 -> 0.06802. Whole-perimeter IoU decreased on all three.
  The transfer rule is not adopted as a default. This integrates spread-rate
  weighting; learned ignition-segment activation and sequential overpass assimilation
  remain unimplemented. Summary: data/edge_causal/elmfire/comparison.md.
- Weather/hotspot audit: edge features already include day-t gridMET wind,
  VPD/ERC/fm100/precipitation and 30-day daily fire-neighbor history. ELMFIRE
  already uses forecast wind and 1/10/100-h moisture, with timestamped hotspots
  in the six hours before issue defining the active edge. Explicit provenance
  and timing limitations recorded in data/edge_causal/INPUTS.md. Historical edge
  training is S-NPP only, not an all-three-VIIRS training corpus.
- Recent corroboration completed for 2025 and available 2026: MODIS supports
  14,082/49,676 and 11,168/42,987 jointly-clear VIIRS fire cell-days, respectively.
  2026 is partial-year input. MODIS absence must not veto VIIRS detections.
- Completed all 2015–2026 corroboration years; per-year counts and summary saved
  under data/edge_causal/corroboration. All six ELMFIRE cases completed, and
  weighted case metadata confirms the learned ADJ_FILE was supplied.

### 21. 2026-11-15 — Opt-in learned perimeter activation
- Implemented FRONT_PFILE + FRONT_PTHRESH for INIT=feds. A one-band probability
  raster must match landscape shape, transform and CRS; covered values must be
  finite in [0,1]. Nodata means no model coverage. Within the inner edge band,
  recent six-hour hotspots always remain active; model probabilities at or above
  threshold add active cells. Uncovered cells retain baseline selection (including
  the baseline whole-edge rule when no detections support an edge). If selection
  is empty, retain and record whole-edge fallback. Outside-perimeter recent
  hotspots retain the existing initialization behavior.
- Three harm-all seeds are averaged; fixed threshold is the mean of their existing
  validation-selected thresholds: 0.049366665383179985. Features use the previous
  complete UTC day. Coarse 0.1-degree candidate probabilities are copied only to
  fuel cells whose centres lie within their geographic footprint; no interpolation
  across gaps or claim of fine-resolution predictive skill. Model identifiers,
  feature date, thresholds, coverage, hotspot support, model additions and fallback
  are recorded in each case. Forecast weather and physical settings match control;
  these runs use ADJ=1 and no learned ADJ_FILE.
- New paired 12-hour forecasts started for 2021-038, 2021-031 and 2020-008 under
  data/edge_causal/activation, separate from the completed spread-weighting pilot.
  Activation remains opt-in; no expansion to other fires or threshold tuning.
  Recent MODIS corroboration remains a separate diagnostic; sequential pass
  assimilation is outside this change.
- Completed all six forecasts and scored against exact +12 h FEDS truth and
  post-issue hotspots. Results below are selected historical pilot cases, not
  evidence of generalization; no threshold tuning on these outcomes.

  | Fire | Arm | Growth IoU | Whole IoU | Boundary mean m | Hotspot hits | Active edge % |
  |---|---|---|---|---|---|---|
  | 2021-038 | activation | 0.04340 | 0.71700 | 982.3 | 5/7 | 28.51 |
  | 2021-038 | control | 0.04355 | 0.71767 | 980.8 | 5/7 | 27.19 |
  | 2021-038 | no_growth | 0.00000 | 0.78423 | 555.1 | 0/7 | 0.00 |
  | 2021-031 | activation | 0.12675 | 0.71598 | 1086.9 | 46/70 | 73.56 |
  | 2021-031 | control | 0.07934 | 0.70289 | 1040.0 | 30/70 | 40.76 |
  | 2021-031 | no_growth | 0.00000 | 0.69946 | 1250.8 | 0/70 | 0.00 |
  | 2020-008 | activation | 0.10634 | 0.49962 | 5450.5 | 249/264 | 36.31 |
  | 2020-008 | control | 0.06047 | 0.51531 | 5989.6 | 249/264 | 23.37 |
  | 2020-008 | no_growth | 0.00000 | 0.81334 | 531.3 | 0/264 | 0.00 |

- Edge model coverage / hotspot-supported / model-added cells:
  2021-038: 107 (1.71%) / 1703 / 83; whole-edge fallback False.
  2021-031: 2156 (57.40%) / 1531 / 1232; whole-edge fallback False.
  2020-008: 920 (20.21%) / 1064 / 589; whole-edge fallback False.
- Growth IoU improved on two fires; whole-perimeter and boundary outcomes are
  mixed. No-growth has substantially better whole IoU on 2021-038 and 2020-008.
  Keep activation experimental and opt-in. The repeated 2020-008 control growth
  IoU is 0.06047 versus 0.06053 in the prior spread pilot; control inputs and
  physical overrides are unchanged, so this small run variation is retained,
  not substituted with the old result.
- Verification: behavioral tests pass for high-probability activation, hotspot
  protection, nodata baseline preservation (including the no-hotspot whole-edge
  rule), empty-selection fallback, outside-perimeter hotspot preservation,
  shape/transform/CRS/band-count rejection, invalid probabilities, changed initial
  phi with identical spread multipliers. All three forecast pairs have identical
  weather, physical overrides, issue time and duration except the two opt-in
  activation arguments. Python compilation and diff whitespace checks pass.
- Reproduce: `uv run tests/test_front_probability.py`,
  `uv run scripts/edge_elmfire.py`, then
  `uv run scripts/edge_pilot_score.py data/edge_causal/activation`.
  Full scores and comparison: data/edge_causal/activation/{scores.json,comparison.md}.

### 22. 2026-11-15 — Weighted learned front, held-out test, outward-band ADJ
- **Weighted front (FRONT_PMODE=weighted).** Covered inner-edge cells without
  recent hotspot support start burning if p > 0 with spread multiplier
  max(p, 0.01) after all other ADJ terms; hotspot-supported, uncovered and
  outside-heat cells x1; p = 0 not ignited (ELMFIRE resets adj < 0 to 1 and
  never tags/spreads adj = 0, so no zero multiplier is emitted). Level-set
  limitation: ELMFIRE advances phi into an unburned cell at that cell's own
  speed, so a multiplier on cells already burning at t=0 barely acts; weighted
  == binary_pos (same ignitions, x1) to <= 0.0001 growth IoU on dev. Weighted is
  in effect "activate every covered edge cell with p > 0".
- **Outward band (ADJ_BAND_PFILE + ADJ_BAND_M + ADJ_BAND_PREF, user-approved).**
  Unburned, model-covered cells outside the start FEDS perimeter whose centre
  is within B m of a perimeter cell centre get clip(p / p_ref, 0.25, 2); all
  else x1; start front = control's. Frozen in manifest.json band_variant before
  any band run: B in {750, 2000} m, p_ref = 0.049366665 (mean validation
  threshold), floor 0.25, cap 2. Same landscapes, HRRR weather, probability
  rasters and physics as the held-out/dev runs. Tests cover emitted adj
  (cap, floor, p/p_ref, uncovered, burning, corner outside band, interior,
  composition with ADJ/ADJ_FILE, unchanged phi/weather/namelist, invalid options).
- **Held out:** 12 fires frozen in manifest.json (2026-08-02T12, +12 h FEDS
  truth, 6 regions), no failures. Five fires have covered_fuel_cells = 0 (no
  2026-08-01 edge candidate near them), so every learned arm equals control
  there; two more (66055, 53363) have ~0 edge coverage. Growth IoU mean / median:

  | Arm | All 12 | Covered 7 | vs control (better/worse, covered) | Whole IoU mean, covered | Hotspots (all) |
  |---|---|---|---|---|---|
  | no_growth | 0 / 0 | 0 / 0 | - | 0.9301 | 0/23 |
  | control | 0.0580 / 0.0238 | 0.0976 / 0.0650 | - | 0.8362 | 19/23 |
  | binary | 0.0633 / 0.0348 | 0.1066 / 0.0650 | 2/0 | 0.8373 | 19/23 |
  | weighted | 0.0545 / 0.0348 | 0.0916 / 0.0650 | 2/2 | 0.8110 | 19/23 |
  | band750 | 0.0581 / 0.0234 | 0.0978 / 0.0655 | 2/3 | 0.8357 | 19/23 |
  | band2000 | 0.0583 / 0.0206 | 0.0981 / 0.0717 | 2/3 | 0.8354 | 19/23 |

- **Development (in-sample, 3 dev fires):** growth IoU mean control 0.0611,
  binary 0.0922, weighted 0.0926, band750 0.0634, band2000 0.0642; band arms
  better on 1/3 fires (2020-008), worse on 2021-031.
- Reading: on held-out fires binary helped 2 fires (66433 +0.038, 65395 +0.025)
  and hurt none; weighted lost 0.10 on 62041 (activating the whole covered edge
  over-grew it). The band moves growth IoU by < 0.001 on average: +0.05 on 62041
  but -0.04 on 65080 and small losses on 66433/65395. No-growth still has the
  best whole IoU everywhere. Nothing here is significant on n = 7 influenced
  fires; keep all three opt-in. Binary remains the least harmful learned rule.
- Limitations: one issue time; FEDS truth; daily 0.1-degree next-day
  probabilities are not calibrated fine-cell spread rates; LF2025 fuels
  (anachronistic for the 2020-21 dev fires); the 2026-08-02 date was used
  earlier for physics-only batch evaluation; model coverage is sparse.
- Reproduce: `uv run tests/test_front_probability.py`;
  `uv run scripts/edge_front_weighted.py {dev,manifest,heldout,band}`;
  `uv run scripts/edge_pilot_score.py data/edge_causal/front_weighted/heldout --manifest data/edge_causal/front_weighted/manifest.json --arms control,binary,binary_pos,weighted,band750,band2000`
  (and `.../dev`); `uv run scripts/edge_heldout_table.py data/edge_causal/front_weighted/heldout data/edge_causal/front_weighted/dev`
  -> data/edge_causal/front_weighted/{heldout_table.md,heldout_table.json,growth_iou_vs_control.png}.

### 23. 2026-11-15 — Seasonal live fuel moisture (GSI proxy) and 20-ft wind factor options
- Before: LH_MOISTURE_CONTENT=90 everywhere (LW ELMFIRE default). Added, both opt-in (defaults unchanged):
  `LIVE_MOISTURE=gsi` (scripts/live_moisture.py; per-case LH/LW constants, ELMFIRE's rasters not used): Jolly-style
  GSI = photoperiod x VPD ramp (0.9-4.1 kPa) x fm100 ramp (5-15 %, stand-in for Tmin, absent from our gridMET
  files), 21-day mean of the days before the issue day; LH = 30 + 90 GSI, LW = 60 + 90 GSI. Ramps are literature
  values, not fitted. Western-summer cases give GSI 0-0.1 (LH 30-39, i.e. cured), far below the old 90.
  `WIND_20FT=f` (elmfire_case.py rescales the weather's 0.87; hrrr_weather.py reads env WIND_20FT). Source check
  (tools/elmfire/build/source): ELMFIRE computes its own canopy/fuel WAF raster (elmfire_init.f90) and midflame wind
  = WS20 x WAF (elmfire_subs.f90), so 0.87 (10 m -> 20 ft) is a separate step and not double counted.
- Choice made on development data only (data/physics_mw/manifest.json, frozen before any held-out run): 4 fires
  (2021-038, 2021-031, 2020-008, Widemouth 66510) x live {const90, gsi} x wind {0.87, 0.6}, control physics. In-sample:
  mean growth IoU const/0.87 .0664, const/0.6 .0630, gsi/0.87 .0932, gsi/0.6 .0849 (area-ratio |log| .90/1.02/.92/.77).
  Chosen gsi + 0.87 (best growth IoU; 0.6 does not help). Dev area ratios still large (0-008 6.4x).
- Held-out (12 frozen 2026-08-02T12 fires, +12 h FEDS, data/physics_mw/heldout_table.md): growth IoU control .0580 ->
  physics_mw .0522 (2 better / 6 worse of 8 with truth growth; mean diff -0.006), whole IoU .760 -> .748, area ratio mean
  37 -> 64 (median 2.7 both), hotspot hits 19 -> 20 of 23. No held-out gain: the dev improvement (4 fires, in-sample,
  driven by cured fuels spreading faster) did not transfer; GSI-lowered LH raises spread and over-predicts area.
  Keep the old constant as default. Caveats: one issue date, 12 fires, per-case (not per-cell) moisture.
- Reproduce: `scripts/physics_mw.py {grid,select,heldout}`; `uv run scripts/edge_pilot_score.py data/physics_mw/heldout
  --manifest data/edge_causal/front_weighted/manifest.json --arms control,physics_mw`; `uv run scripts/edge_heldout_table.py data/physics_mw/heldout`.

### 24. 2026-11-15 — Area-constrained ELMFIRE: a growth model decides how much, ELMFIRE where
- Idea: ELMFIRE over-predicts area (control area ratio median 2.7, mean 37 on the 12 held-out fires). Train a model on the
  harmonized MODIS/VIIRS record to say how much a fire grows in a day, convert to km2, and cut ELMFIRE's arrival map at the
  isochrone that gives that area (start footprint kept). Code: `scripts/growth_dataset.py`, `growth_train.py`, `growth_report.py`,
  `area_constrain.py`; notes `data/growth/NOTES.md`.
- Dataset: events = space-time clusters on the 0.1 deg daily grid (gap 2 days, 8-neighbour, catalog persistent-heat rule), from the
  tensors (viirs 2012-24, raw and harm 2003-11; harm = strict p_viirs >= 0.5). No pixel counts exist, so the peak filter is >= 5
  cells (catalog: 30 pixels) and the density filter is dropped. One row per event-day t (first day to 2 days after the last fire
  day); target = new fire cells on t+1 (clear-looked, none burned in t-29..t, within 2 cells of the footprint so far). Features:
  size, last three days' footprint and new cells, days active/since fire, gridMET on t and t+1 (t0 variant drops t+1), fuel
  fractions/canopy/elevation/roughness over the recent edge, season, lat/lon. Rows (train 2003-19 / val 2020 / test 2021-24):
  harm 9009/934/2903 (events 491 in train), raw 10268/934/2903, viirs-only 5134/934/2903. Mean target 0.52 new cells per day, 71% zero
  (viirs); a cell is ~95 km2, so most growth is below one cell and the task is weak by construction.
- Model: LightGBM (tweedie or log1p regression; separate zero-growth classifier), 2x2 grid (objective, leaves 15/63), 3 seeds, picked by validation MAE.
  Test (2021-24, same rows every arm, t1 = Aug 2-style next-day weather as perfect forecast): see `data/growth/test_table.md`.
  harm MAE 0.556, Spearman 0.399, zero-growth AUC 0.760; raw 0.560 / 0.414 / 0.767; viirs-only 0.571 / 0.395 / 0.757 (t0 variant: 0.394-0.410,
  almost the same). Predicting zero has MAE 0.519, i.e. no arm beats it on MAE (zero-inflated target); the signal is in ranking (single-feature
  Spearman: g0 0.26, n_t 0.26). Extra history helps (both pre-2012 arms beat viirs-only by ~0.015 MAE), but raw >= harm on rank
  and AUC by 0.003-0.015 (seed sd 0.002-0.004): no benefit of harmonization here. Exploratory: test years were scored once but the grid was small.
- Area conversion (`data/growth/area_conversion.json`, in-sample, 8 FEDS-archive fires, 6 matched, 82 event-days): FEDS daily growth km2 / observed new cells =
  45.7 km2 per cell (r2 through the origin 0.22, Spearman 0.58). Forecast area = 45.7 x predicted cells x 0.5 (12 h of the day; uniform-growth assumption).
- Held-out (12 frozen fires, issue 2026-08-02T12, truth FEDS +12 h; features from Aug 1 VIIRS history and gridMET; t1 uses Aug 2 gridMET, a
  perfect-forecast stand-in; t0 does not; oracle = true FEDS growth area, upper bound, uses truth): `data/growth/heldout_eval/comparison.md`.
  Growth IoU mean/median: no growth 0 / 0 (n=10), control 0.058 / 0.024, areacon_t1 0.061 / 0.000, areacon_t0 0.062 / 0.000, oracle 0.082 / 0.067.
  Whole IoU: control 0.760, areacon_t1 0.858, t0 0.859, oracle 0.865, no growth 0.910. Area ratio median: control 2.71, t1 0.12, oracle 1.00.
  Better than control on growth IoU in 3 of 12 (t1, t0), 5 (oracle). Hotspot hits 15/23 vs control 19/23.
- Reading: the cut fixes ELMFIRE's over-area (whole IoU +0.10) but the predicted areas are tiny (0.0-12 km2) because the model predicts ~0.4
  cells for every fire, so it lands near no growth (whole IoU 0.91) and loses hotspot hits; even with the true area the growth IoU is only 0.08 (where, not how much, is the limit) .
  Caveats: 12 fires, one date; 6 of 12 fires have no VIIRS cluster at 0.1 deg on Aug 1 (zero predicted growth); k fitted in-sample on few fires.

### 25. 2026-11-15 — Lower/upper forecast cases; does harmonized history improve the tail? (`scripts/growth_bounds.py`)
- Cases: lower (most likely) = entry 24's area-constrained forecast (growth model harm, t0 = day-t features, x 45.7 km2/cell x 0.5). Upper (worst case) =
  the q0.9 (frozen) of next-day growth among the K=100 (frozen) nearest ANALOG event-days (standardized size, recent growth, days active, season, lat/lon, day-t
  wind/VPD/ERC/FM100, fuel fractions) in the arm's training rows (<= 2019), same conversion, max with lower; footprint = control (or, where local, the earliest-arrival
  UNION of the fuelwind16 + physics3 members) arrival map cut at that area. Only Widemouth 2 (66510) has members locally (19); the other 72 use the control run.
- Tail calibration, test 2021-24 (2903 event-days, 146 events; 312 in the largest-growth decile), `data/bounds/tail_calibration.md`. Coverage = share of days with growth
  <= predicted q90 (target 0.90; discrete target with 71% zeros, so ties push it above 0.90): harm 0.939, raw 0.941, viirs-only 0.932, constant pool q90 0.950.
  Pinball(0.9): harm 0.2190, raw 0.2273, viirs-only 0.2329, constant 0.2914, zero 0.467. Tail coverage (largest decile): harm 0.45, raw 0.48, viirs-only 0.39;
  sum pred / sum obs in that decile 0.76 / 0.72 / 0.65. Paired pinball (event-block bootstrap): harm - raw -0.008 (CI -0.026..+0.003), harm - viirs-only
  -0.014 (CI -0.036..+0.0003): the ordering favours harmonized history but is not significant; the analog (conditional) q90 beats a constant q90, and every arm
  under-covers the extreme days (the top decile is ~half covered). The ~0.9-0.94 coverage is mostly ties, not a calibrated tail.
- Held-out, 12 fires, +12 h vs FEDS (observed growth 67 km2 in total; `data/bounds/heldout_table.md`): growth IoU mean / recall (pooled) / mean false-alarm km2:
  no growth 0 / 0 / 0; lower 0.062 / 0.135 / 2.7; upper (harm) 0.060 / 0.269 / 11.4; control 0.058 / 0.361 / 20.5. Whole IoU 0.909 / 0.889 / 0.784 / 0.774. The upper case
  recovers about 3/4 of the control's recall at about half the false-alarm area; raw and viirs-only uppers are nearly the same (0.283 recall, 13.2 km2).
- Export: lower and upper GeoJSON for all 73 Aug 2 forecasts (`earth/public/data/forecasts_bounds`, index.json lists areas and footprint source). Caveats: 12 fires/one date;
  harm/raw/viirs-only differences within noise; the K-NN feature set and K were chosen once without tuning; weather/fuel for fires without a VIIRS cluster looked up on the 0.1 deg grid.

### 26. 2026-11-15 — Burn-scar fuel correction from the harmonized record (`scripts/burnscar.py`, `BURNSCAR_*` in `elmfire_case.py`)
- Idea: LANDFIRE fuels may not show recent fires, so ELMFIRE would spread freely into ground that burned lately. New opt-in (default unchanged)
  `BURNSCAR_FILE=path BURNSCAR_YEARS=N BURNSCAR_MULT=m`: fuel cells whose burn-history cell has years-since-fire <= N get spread multiplier m after every other ADJ
  term (m = 0: non-burnable, fbfm40 99). Burn-history cells that touch the fire's own start area (burned at issue, FEDS perimeter, burning cells) are excluded
  whole. Emitted adj/fuel tested in `tests/test_burnscar.py` (3 mask/adj/fuel/composition/validation checks, plus a coarse-raster exclusion check).
- History rasters (`data/burnscar/rasters/ARM_ISSUE.tif`, 0.1 deg, years since last fire, -1 = none, 2003 to the day before issue; `rasters.json`): pre-2012 harm =
  strict `p_viirs >= 0.5`, raw = MODIS Terra/Aqua presence, viirs-only = nothing; 2012+ VNP14A1 fire > 0 for all arms. Consequence: the three arms are
  identical in any window starting after 2011. Cells differing (2026-08-02): N <= 10: 0; N = 15: harm vs raw 616, harm vs viirs-only 235; N = 23 (all history): 7505 / 3548.
  So with N in {1,2,3,5} harm vs raw vs viirs-only cannot differ for these fires; the arms were still run separately and are identical.
- Finer variant (VIIRS 375 m): not built. `data/raw/viirs_fire` holds only 2026 days 211-218 (the days around the forecast), no multi-year archive. A whole 0.1 deg
  cell (~85 km2) counts as burned if any pixel fired: over-inclusive.
- Dev choice (harm arm, 3 dev fires + Widemouth 66510, N in {1,2,3,5} x m in {0, 0.3}; in-sample): mean growth IoU control 0.0664; m = 0 0.0678 and m = 0.3 0.0674
  for every N (N makes no difference; per-fire growth IoU control 0.044/0.079/0.060/0.082 (2021-038, 2021-031, 2020-008, 66510), m = 0: 0.044/0.080/0.065/0.082).
  Rule (frozen in `data/burnscar/manifest.json` first): best within 0.002 ties go to the smaller perturbation. Chosen N = 1, m = 0.3; gain +0.0009 is below 0.002 (`no_dev_benefit` true).
- Held-out (12 frozen 2026-08-02T12 fires, same cases/weather as control; `data/burnscar/heldout_table.md`): scar_harm = scar_raw = scar_viirs_only = control to every
  reported digit (growth IoU 0.0580 mean / 0.0238 median, whole IoU 0.7601, area ratio 36.97 mean / 2.71 median, false growth 0.911; no_growth growth IoU 0, whole IoU 0.9098). No fire changed (0 better / 0 worse).
- Coverage: 11 of 12 held-out landscapes contain scar cells (<= 1 y after exclusion; 4-72% of 1.0-1.6 M fuel cells; 66055 none; 66433 210 k, 65395 43 k, 340 603 k, 53095 843 k), but
  every history cell touching the start area is excluded (up to 640 k cells) and a 0.1 deg cell is 8-11 km, so the remaining scar starts well beyond what a 12 h spread reaches; the correction is inert here.
- Caveats: coarse history cells plus whole-cell own exclusion make the option nearly inert at 12 h; a useful test needs a fine (perimeter-based) scar map and fires that run into old scars. LF2025 fuels
  already reflect disturbance through about 2024, so only 2025-26 scars could matter for the held-out date. Dev numbers in-sample; N makes no difference. Not recommended for the demo.

### 27. 2026-11-15 — Containment status used for evaluation and display only (`scripts/containment_aug2.py`, `scripts/containment_split.py`)
- Decision: forecasts stay unsuppressed (free-burning potential, for planning containment). Containment changes no input, parameter or forecast; it only splits the scores and labels the display.
- Data: NIFC WFIGS Incident Locations YearToDate, matched to the 76 Aug 2 FEDS fires as in feds_to_earth_json.py (origin within 0.05 deg of the outline; largest candidate wins; distance recorded). Status at 2026-08-02T12:00Z from dates only: contained if ContainmentDateTime/ControlDateTime/FireOutDateTime <= issue. Result: 2 contained (48632 Shore, 62590 Elephant), 44 uncontained, 30 unmatched. Output data/containment/aug2_containment.json.
- Split (data/containment/split_table.md). Held-out 12: 0 contained, 7 uncontained, 5 unmatched. Uncontained (n=7, 6 with growth): control growth IoU 0.104, recall 0.52, whole IoU 0.744, median area ratio 3.7; lower 0.113 / 0.20 / 0.897 / 0.64; upper_harm 0.109 / 0.48 / 0.761 / 2.7; no growth whole IoU 0.933. Unmatched (n=5, 4 with growth, 1 km2 total observed): control 0.017 / 0.03 / 0.815. Aug 2 batch with +12 h truth: 7 uncontained, 12 unmatched, 0 contained (control growth IoU 0.095 vs 0.066).
- Reading: the held-out and batch sets contain no contained fire, so the split cannot yet show whether suppression explains over-prediction (area ratio ~3.7 on uncontained fires). The unmatched group is mostly small fires that are not in WFIGS (>= small incidents), where all cases are near-trivial.
- Caveats: dates only (a fire with a line but no date counts as uncontained); PercentContained is the latest value (e.g. 66510 shows 100% now but is uncontained at issue), not as of issue; matching is by proximity and largest incident, so a wrong incident is possible; n is tiny, differences descriptive. Batch recall and lower/upper are not stored outside the held-out 12.
- Display: /api/fires/:id gains `containment` (from earth/public/data/containment/*_containment.json by issue day); the ops detail shows "Containment as of forecast: ..." and "Unsuppressed spread potential — firefighting not modelled". sw.js v42.

### 28. 2026-11-15 — Growth model trained on uncontained / semi-contained fire-days: does harmonized 2003-2011 history help? (`scripts/growth_uncontained.py`)

Hypothesis (user): an unsuppressed growth model should be trained on fire-days not yet contained; harm adds many such days for 2003-2011, so harm should beat raw and viirs-only. Out of scope: contained fires.
- Labels (rules frozen before scoring). Train/val (2003-2020): ICS-209-PLUS wildfire sitreps (St. Denis et al. 2023, figshare 19858927; only the wildfire zip, 49 MB, in data/growth_uncontained/ics209/, not committed). Row = growth event-day; link = nearest incident point of origin within 0.3 deg (about 30 km) whose window [discovery-1 d, last sitrep+14 d] holds the date; status = percent contained of the latest sitrep on or before the day (0 before the first). Main label unc80 (< 80%: uncontained plus semi-contained, includes the free-burning early period of later-contained fires); sensitivity unc50 (< 50%). Test (2021-2024): WFIGS incident locations (wildfire, >= 300 acres; scripts/growth_uncontained_fetch.py), unc = before min(Containment, Control, FireOut) date (no daily percent exists), same rows for every arm: 2162 of 2903 test rows, 112 events.
- Match rates (data/growth_uncontained/match_rates.md): harm 64.7%, raw 64.1%, viirs 2012-2020 75.8% (ICS); test 77.9% (WFIGS). Unmatched rows are excluded from the unc subsets.
- Training rows (years <= 2019; MODIS rows in brackets): harm all 9009 (3875), unc80 5388 (2017), unc50 4518 (1613); raw all 10268 (5134), unc80 6065 (2694), unc50 5138 (2233); viirs-only all 5134, unc80 3371, unc50 2905. So harm adds 2017 unc80 fire-days over viirs-only (raw: 2694; harm retains 75% of raw's).
- Models as growth_train.py (LightGBM, same grid/features), 3-seed ensemble, grid chosen by val MAE on unc80 2020 rows, evaluated on the 2162 unc test rows. Table (variant t0, Spearman / zero AUC / analog-q90 pinball), results in data/growth_uncontained/results.md:
  - trained on unc80: harm 0.404 / 0.764 / 0.1877; raw 0.400 / 0.767 / 0.1884; viirs-only 0.398 / 0.754 / 0.1867.
  - all rows (reference): harm 0.395 / 0.762 / 0.1830; raw 0.406 / 0.767 / 0.1858; viirs-only 0.394 / 0.759 / 0.1865.
  - Paired event-block bootstrap, unc80, harm minus raw: Spearman +0.005 (-0.007 to +0.017), AUC -0.003 (-0.011 to +0.004), pinball -0.0007 (-0.006 to +0.005). Harm minus viirs-only: Spearman +0.006 (-0.006 to +0.019), AUC +0.010 (+0.001 to +0.020), pinball +0.001 (-0.004 to +0.006). unc50 and t1 agree in sign and are no stronger (unc50 t1 harm-raw AUC -0.011, CI -0.018 to -0.003, i.e. raw better).
- Conclusion: the hypothesis is not supported. Restricting training to uncontained/semi-contained rows does not make harm beat raw (differences are within noise, raw is nominally equal or better); harm vs viirs-only is a small, mostly non-significant gain (one AUC CI excludes zero at unc80, none at unc50 or t1). Restricting to unc rows did not improve any arm over all rows either (it shrinks the training set by about 40%). Caveats: 112 test events; matching is by proximity and misses about a quarter of rows; ICS stops in 2020 and WFIGS has no daily percent, so train and test labels differ in kind; in-sample selection only on 2020 val; the analog-q90 pool coverage is about 0.94 for every arm (over-covering), unchanged by this.

### 29. 2026-11-15 — Where does it grow? ELMFIRE arrival-time ranking vs a distance buffer and a downwind rule, "how much" removed (`scripts/where_skill.py`)
Question: does the ELMFIRE physics run (adj1, INIT=feds, 12 h) know which cells grow, beyond what a planner gets from "nearest to the fire edge" or "nearest, stretched downwind"? Only location is tested: every method is scored on the same candidate set and, for the area metrics, is given exactly the observed growth area.
- Fires (frozen in `data/where_skill/manifest.json` from eligibility only, before any ranking): 2026-08-02T12 fires that are uncontained and incident-matched (`data/containment/aug2_containment.json`), have an adj1 run, an exact FEDS perimeter at +12 h, observed burnable growth, and HRRR weather files locally. n = 26 (all from `data/perimeter_batch/aug2_local`; the Hyak-pulled `data/demo_pull` runs were mostly unusable here because their landscape files are not local: 5 fires dropped for that reason, plus 6 with no +12 h perimeter, 6 with no observed burnable growth in domain). Second group (in-sample-ish for method choices): 2021-038, 2021-031, 2020-008 (dev control arm) and 66510, n = 4. Sensitivity: the 6 primary fires that also have a held-out front_weighted control run (a different physics arm, LH moisture 90) rescored with it.
- Candidates: burnable (FBFM40 > 100) cells outside the start footprint (FEDS at issue | ELMFIRE toa = 0), in the union of ELMFIRE's 12 h reach and a 2 x (max observed advance) buffer; identical for every method. Observed = FEDS +12 h growth cells in that set. Methods: elmfire (arrival time, unburned last, ties by distance), buffer (distance to start), downwind (d * (1 - e cos theta), ellipse polar form from the FBP length-to-breadth of the mean HRRR wind, domain-mean 12 h wind vector; frozen, not tuned). The wind-ellipse model (`ellipse_spread.py`) was not run separately: it needs a GFS wind file and a different state input, and the downwind rule is its distance geometry.
- Result, primary n = 26 (mean; paired bootstrap 95% CI over fires, ELMFIRE minus baseline): AUC 0.863 vs buffer 0.880 vs downwind 0.825; ELMFIRE - buffer -0.017 [-0.045, +0.006], ELMFIRE - downwind +0.038 [+0.009, +0.067]. Recall at observed area (= precision) 0.277 vs 0.241 vs 0.220; ELMFIRE - buffer +0.037 [-0.018, +0.085] (wins 19/26), ELMFIRE - downwind +0.057 [+0.002, +0.110]. Growth IoU at observed area 0.170 / 0.148 / 0.133; differences +0.022 [-0.016, +0.055] and +0.036 [-0.004, +0.074].
- Dev group n = 4 (in-sample-ish): ELMFIRE is worse than both baselines (recall 0.217 vs buffer 0.341 vs downwind 0.352; ELMFIRE - buffer -0.124 [-0.204, -0.038]). Control-arm sensitivity n = 6: recall 0.220 vs buffer 0.156 vs downwind 0.219, all CIs include zero.
- Verdict as-is: on the Aug 2 fires ELMFIRE's arrival ordering is no better than a plain distance buffer in ranking quality (AUC -0.017, CI includes 0), slightly better when forced to pick the observed area (+0.037 recall, CI includes 0), and better than the frozen downwind rule only by a small margin. So the evidence does not show that ELMFIRE knows where beyond proximity; the dev fires point the other way. The downwind rule is worse than the buffer, i.e. a domain-mean wind direction is a poor guide here.
- Caveats: FEDS boundary uncertainty about 375 m is comparable to the max advance of many fires (0.1-0.5 km); many fires are small; n is 26 and 4 with heavy per-fire variance; observed growth includes FEDS infill and perimeter smoothing that no method models; the buffer is evaluated from the same footprint ELMFIRE used (an advantage that ELMFIRE's own growth is judged against); the domain mean wind is crude; ELMFIRE cells never reached are ranked by distance, so ELMFIRE is a buffer hybrid beyond its reach. Outputs: `data/where_skill/results.md`, `results.json`, `figures/where_skill.png`.

### 30. 2026-11-15 — Fire-season trends 2003-2025, raw vs harmonized, and the 2012 step (`scripts/fire_trends.py`)
Question: does the raw MODIS-to-VIIRS record carry an artificial 2012 step / trend that the harmonized series removes?
- Method: from the History calendar's daily series (same 9 region boxes, same NOAA-20 gap fill), per region and year 2003-2025: annual fire-active cell-days (gap years scaled to a full year), season start/end (day of year when cumulative activity passes 10% / 90%, missing days counted as zero), season length, active days (daily value >= 1 cell). Trend: Theil-Sen slope + Mann-Kendall p. Step: mean 2012-2025 minus 2003-2011 (permutation p, 20000 draws) and a Pettitt change point. Outputs: `earth/public/data/trends/*.json`, `data/trends/trends_table.md`, `data/trends/figures/raw_vs_harmonized_us.png`.
- US annual activity: raw slope -870 cell-days/yr (MK p 0.004), step 2012 -15,915 (perm p <0.001, Pettitt 2012 p 0.001); harmonized -55/yr (p 0.75), step -1,313 (p 0.37), Pettitt 2013 p 0.74. The raw record's apparent decline is almost entirely the sensor change (MODIS Terra+Aqua union gives more cells than VIIRS); harmonized shows no trend and no step.
- US season length: raw +0.7 d/yr (p 0.007), step +7 d (p 0.04); harmonized +0.4 d/yr (p 0.19), step +2 d (p 0.50). Season start/end: no significant US trend in either (end raw +0.3 d/yr p 0.04, harmonized p 0.19).
- Regions: Southeast activity raw -343/yr (p 0.03, step p <0.001, Pettitt 2012) vs harmonized +26/yr (p 0.84, step p 0.42). Southwest activity raw -26/yr (p 0.001, step p <0.001) vs harmonized -14/yr (p 0.09), a step of -262 that stays significant (p 0.013), so harmonization does not remove everything there. Pacific NW, Rockies, California: no significant trend or step in either series.
- Not clean: active days (>= 1 cell) is uninformative for the US (every day active) and the harmonized series shows a spurious negative 2012 step in the Southwest (-42 d, p <0.001) and Southeast (-3.7 d), because an expected count below 1 cell on quiet days is not the same as VIIRS flagging a cell; treat that metric as unreliable for harmonized data. Season length is noisy year to year (sd about 7 d), so a 23-year trend has low power.
- Caveats: counts are 0.1 degree (about 10 km) cell-days, not area burned; the record starts in 2003 because Aqua starts in 2002; regions are lon/lat boxes so edges and first-match assignment are approximate; the mean-difference step test confounds a real trend with a step (Pettitt agrees only when the break year is 2012-2013); 2012-2025 harmonized is VIIRS itself, so the harmonized "no step" result relies on the 2003-2011 correction fitted on 2012-2026 overlap (in-sample for the correction, though trends are not fitted to it).
- Display: History page "Trends 2003-2025" card; fire watch detail shows "This week vs 2003-2025: Nth percentile (region)" from the calendar's harmonized pct2026.

### 31. 2026-11-15 — Size-calibrated worst case: ELMFIRE/distance blend footprint, power-law growth scale (`scripts/worstcase_calibrate.py`)
Problem: the entry-25 upper case captured only 27% (pooled, uncontained held-out 7) of +12 h growth because its footprint is a cut of one ELMFIRE run and its area (analog q90 x 45.7 km2/cell x 0.5) is often one cell regardless of fire size. Post-processing only; no new runs.
- Footprint: candidates = burnable cells outside the issue-time active perimeter (FEDS at issue | toa = 0); score s = w * rank(ELMFIRE arrival, earliest over local fuelwind16/physics3 members, unburned last) + (1-w) * rank(distance to the perimeter), w in {0, .25, .5, .75, 1}; lowest s until area A.
- Area: A = m * G(size), G = 0.171 * size_km2^0.696 (log-log OLS of observed +12 h growth on fire size at issue, 24 calibration fires; no single-cell cap). Chosen over recent-growth-based scales to keep one fitted law that every fire has (73 export fires, not all have 12-24 h of FEDS history).
- Size classes frozen from sizes only, before any recall: small < 10 km2 (1,000 ha), medium 10-100 km2, large > 100 km2; calibration n = 7 / 6 / 11 (>= 5 each, no pooling needed).
- Calibration (fires = where_skill manifest uncontained matched Aug 2 fires NOT in the frozen held-out 12, plus dev 2020-008, 2021-031, 2021-038, 66510; n = 24, FEDS +12 h growth): per class, smallest m on a frozen grid with pooled recall >= 80% for each w, then least false-alarm area. Result (`data/worstcase2/calibration.md`): small w 0, m 18.9 (recall 0.81, false alarm 68 km2 vs 6.6 km2 observed); medium w 0, m 22.8 (0.83, 247 vs 25.7); large w 0, m 33.1 (0.81, 3,646 vs 419). The w rows differ little (areas are large enough to cover most of the reachable ring); w = 0 (pure distance) has the least false alarm, i.e. no evidence ELMFIRE arrival ordering helps once the area is this big (consistent with entry 29).
- Held-out 12, evaluated once (`data/worstcase2/heldout.md`), uncontained n = 7, observed growth 65.6 km2, pooled recall / false-alarm km2 total (mean) / whole IoU mean: new worst case 0.889 / 1,413 (202) / 0.473; old upper 0.273 / 133 (19) / 0.761; control run 0.366 / 243 (35) / 0.744. All 12: 0.878 / 1,463 / 0.446 vs 0.269 / 137 / 0.784 vs 0.361 / 246 / 0.760. Per class (uncontained): small n=0 (all 4 held-out small fires are unmatched; all 4: recall 0.16, FA 23 km2 vs observed 1.0 km2), medium n=3 recall 0.80 (old 0.82, FA 91 vs 55 km2), large n=4 recall 0.90 (old 0.23, FA 1,321 vs 79 km2).
- Reading: the 80% target is reached on held-out (0.89 pooled, driven by the large fires), at the price of about 10-20 km2 of false alarm per km2 of observed growth in the large class. Heavy-tailed growth means pooled 80% is bought with area that the typical fire does not burn; the whole-IoU falls from 0.76 to 0.47. This is a worst-case footprint, not a forecast.
- Caveats: few fires per class (6-11 calibration, 3-4 held-out per class, 0 uncontained small); one date; FEDS edges ~375 m so small-fire growth is mostly noise (small-class recall 0.16 held-out); pooled recall is dominated by a few fast fires; G is a size-only law (no weather/recent growth), m absorbs the heavy tail; a 4-fire dev group is in the calibration set; candidate cells are burnable only, so growth on non-burnable cells (FEDS infill) cannot be captured. The ops label now reads "Worst case: sized to capture ~80% of growth for fires of this size"; the technical page still describes the old method.
- Export: all 73 `*-upper.json` re-written (`bound` block: method, size_class, target_capture, w, m, fire_size_km2, growth_scale_km2, area_km2, old_area_km2); index.json upper areas sum 7,025 km2 vs 413 km2 before; lower files unchanged.

### 32. 2026-11-15 — Display smoothing of the most-likely and worst-case outlines (display only)
- What: the Aug 2 lower and upper files were re-polygonized (`scripts/smooth_bounds.py`, `FORECAST_SMOOTH_M=120` in `scripts/forecast_to_geojson.py`). Each cumulative footprint (start, <= 3 h, <= 6 h, <= 12 h) is upsampled 3x, Gaussian-blurred (sigma 120 m), thresholded at the level that keeps its cell count, holes filled, specks under 5 ha dropped, then re-nested.
- Why: the size-calibrated worst case (entry 31) selects scattered cells from a blended score, so the map showed hundreds of fragments per fire (Sinlahekin 12 h band: 555 polygons -> 4).
- Numbers: worst-case growth acres new/old over 71 fires with growth: median 1.000, range 0.993-1.090 (filled holes add area). Population exposure re-run on the smoothed files.
- Caveats: rasters, recall and all scores are unchanged (computed on cells, not on these outlines); the drawn outline now includes small unburned islands inside the footprint, and the start polygon is smoothed by up to ~1 cell.

### 33. 2026-11-15 — Multi-day verification: Aug 3, 4, 5 issues on Hyak (held-out days), and the 11-member worst-case ensemble
- What: the frozen manifest (`data/multiday/manifest.json`, uncontained + WFIGS-matched at issue, set before any run) was run on Tillicum (jobs 481215/481383/481412; Hyak elevation from LANDFIRE 30 m, `LANDSCAPE_DEM=landfire`). Model = Aug 2 demo physics (adj1) unchanged; no choice was made on these days. 240 tasks: 187 complete; 43 excluded by rule (39 no VIIRS hot cells in the 6 h before issue, 4 no FEDS start), 10 network failures not retried. Total Hyak spend $27.62.
- Where skill (`scripts/where_skill.py`, `data/where_skill/2026080{3,4,5}/results.md`), recall of observed +12 h growth at the observed area, ELMFIRE / buffer / downwind:
  - Aug 3 (n=31): 0.273 / 0.197 / 0.172; ELM-buffer +0.075 [+0.025, +0.124], ELM-downwind +0.100 [+0.054, +0.148]
  - Aug 4 (n=29): 0.331 / 0.252 / 0.224; +0.079 [+0.015, +0.142], +0.106 [+0.042, +0.170]
  - Aug 5 (n=37): 0.361 / 0.282 / 0.252; +0.079 [+0.021, +0.143], +0.110 [+0.053, +0.170]
  - Pooled 97 fire-days: 0.324 / 0.246 / 0.218. Growth IoU at observed area beats both baselines on every day with CIs above zero. AUC stays a tie with the buffer (-0.007 to -0.031, CIs span 0).
- Reading: on held-out days ELMFIRE locates the next 12 h of growth better than a distance buffer or a downwind rule, about one third more captured growth at the same area. This is stronger than Aug 2 (entry 29: 0.277 / 0.241 / 0.220, CI on ELM-buffer spanning 0) and replicates across three independent issue days.
- Worst-case ensemble (`scripts/multiday.py recall`, uncut arrival maps): mean recall control vs union of 11 members (wind dir +-20 deg, speed x0.75/1.25, dead moisture +-2): Aug 2 0.531 -> 0.604 (n=31), Aug 3 0.529 -> 0.593, Aug 4 0.568 -> 0.627, Aug 5 0.564 -> 0.634. The union is larger than the control, so this is not an equal-area gain.
- Caveats: fire-days are not independent (the same fire appears on up to 3 days), so the pooled CI is optimistic; per-day CIs are the honest unit. Mostly slow days (advance < 2 km, ~5 mph). FEDS +12 h edges ~375 m. The 10 network failures are random, not outcome-related.

### 34. 2026-11-15 — Worst case graded on capture: capture vs area marked, held-out Aug 3-5 (`scripts/capture_curve.py`)
- What: the worst case is now graded on capture (share of the observed +12 h growth inside the marked area) rather than growth IoU, which penalises a deliberately generous envelope. To ask whether ELMFIRE's shape helps a capture-graded envelope, capture was computed at marked areas of K x the observed growth (oracle-sized, so only the ranking differs) on the 97 uncontained fire-days of entry 33, for the where_skill rules plus the 11-member union (earliest arrival over members, then distance). `data/capture_curve/results.md`.
- Pooled capture, buffer / downwind / ELMFIRE control / ELMFIRE union; union minus buffer (95% fire-day bootstrap CI); fire-days union > buffer / < buffer:
  - 1x: 0.242 / 0.240 / 0.309 / 0.323; +0.081 [+0.046, +0.116]; 63 / 31
  - 2x: 0.397 / 0.387 / 0.447 / 0.457; +0.059 [+0.023, +0.093]; 62 / 31
  - 3x: 0.512 / 0.494 / 0.543 / 0.555; +0.043 [+0.013, +0.073]; 58 / 34
  - 5x: 0.670 / 0.645 / 0.684 / 0.683; +0.013 [-0.010, +0.037]; 44 / 41
  - 10x: 0.867 / 0.840 / 0.874 / 0.873; +0.006 [-0.004, +0.019]; 25 / 34
- Reading: ELMFIRE's shape adds capture up to about 3x the observed area; from about 5x a distance buffer captures as much. The 80% worst case (entry 31: 0.889 pooled on 7 held-out, ~22x the observed growth area) sits in the regime where shape does not matter, consistent with its calibration choosing w = 0 (pure distance). The union adds ~0.01 over the control at equal area: the ensemble's gain in entry 33 came mostly from marking more area.
- Site: Technical page verification now grades the worst case on capture (table above), the most-likely table drops the stale old worst-case row.
- Caveats: oracle-sized areas (the real worst case sizes from fire size, not the observed growth); fire-days not independent; buffer candidates limited to 2x the observed max advance (where_skill domain), which favours the buffer; mostly slow days.

### 35. 2026-11-15 — Worst case ordered by ELMFIRE ensemble arrival (w = 1), re-calibrated to the same 80% target
- What: user decision after entry 34. `worstcase_calibrate.py` with `WORSTCASE_W=1.0 WORSTCASE_OUT=data/worstcase3` (classes.json copied unchanged from worstcase2): candidate cells are ordered by earliest arrival over the ensemble members, then by distance from the perimeter, instead of pure distance (w = 0). The area multiplier m was re-calibrated per class on the same calibration fires to reach 80% pooled capture: small 20.7, medium 25, large 36.4 (was 18.9 / 22.8 / 33.1).
- Held-out 12 (frozen), uncontained 7, graded on capture: pooled capture 0.905 (was 0.889 with w = 0), false alarm 1,557 km2 total (was 1,413), predicted 1,616 km2 (was 1,471). Re-exported 73 upper files, smoothed (entry 32), population exposure re-run.
- Reading: same capture regime as before (entry 34: shape matters little past ~5x area). Where ELMFIRE's 12 h ensemble reach is smaller than the worst-case area, the remainder is filled by distance, so large-fire worst cases are still mostly a band around the ELMFIRE footprint.
- Caveats: one issue date for calibration; 7 held-out uncontained fires; capture is pooled (dominated by the large fires).

### 36. 2026-11-15 — Does the best "where" model depend on fire type? (`scripts/skill_by_class.py`, exploratory)
- What: the 97 held-out uncontained fire-days of entry 33 split by issue-time quantities only (fire size at issue with the worst-case class bounds 10 / 100 km2; mean HRRR wind tertiles; ELMFIRE's predicted 12 h reach / fire size tertiles). Mean recall at observed area. `data/skill_by_class/results.md`.
- ELMFIRE - buffer (95% CI) by size: small < 10 km2 (n=31) +0.000 [-0.050, +0.054] (0.358 vs 0.357); medium (n=32) +0.084 [+0.028, +0.141]; large >= 100 km2 (n=34) +0.143 [+0.089, +0.202] (0.262 vs 0.119). ELMFIRE beats downwind in every size class.
- By wind: calm +0.063, mid +0.121, windy +0.051 [-0.016, +0.125]. By ELMFIRE predicted spread: low +0.136, mid +0.122, high (mostly small fires) -0.022 [-0.072, +0.029] (buffer nominally best).
- Reading: ELMFIRE is best or tied in every group; its edge grows with fire size. On small fires (and those ELMFIRE predicts will grow a lot relative to their size, mostly the same fires) it ties a buffer, plausibly because their 12 h advance is comparable to the FEDS edge uncertainty (~375 m). Routing small fires to a buffer would not raise skill (a tie), so the location model stays ELMFIRE for all; fire-type dependence is kept where it matters, in sizing (the worst case's per-class areas, entry 31/35).
- Caveats: exploratory, splits chosen after the multi-day results (9 groups, no multiple-comparison correction); tertile cut points from these same fire-days; fire-days not independent.

### 37. 2026-11-15 — Head-to-head vs PyreCast (operational ELMFIRE, Pyregence), issue 2026-08-13T12Z, FEDS truth at +12 h (preliminary, n = 8)
- What: frozen manifest (`data/h2h/manifest_20260813.json`, `scripts/h2h_manifest.py`) of FEDS fires uncontained + WFIGS-matched at issue that overlap a PyreCast fire with a complete run in [issue - 18 h, issue] (latest run; lags 0.65-15.5 h): 28 fires. Ours = adj1 control, unchanged (Hyak job 483133, $0.45 est.). PyreCast = public archive ToA rasters (https://f005.backblazeb2.com/file/fire-forecast-archive/, p10-p90), predicted growth = arrival <= T+12 h - run time. Scored on our 37.5 m grid, growth = FEDS(T+12) - FEDS(T) on burnable cells (`scripts/h2h_score.py`, `data/h2h/results_20260813.md`).
- Scored 8 fires (11 no FEDS perimeter at T+12 h in the large-fire collection, 7 our runs failed: 5 no VIIRS hot cells by rule, 2 file errors; 2 no burnable growth).
- Ranking at equal area (recall of top-N cells, N = observed growth), pooled / per-fire mean: ours 0.234 / 0.236; buffer 0.173 / 0.145; PyreCast p50 0.116 / 0.185 (p30 best at 0.125 / 0.202). Ours - PyreCast p50 pooled +0.118 [+0.035, +0.140], per-fire mean +0.051 [-0.022, +0.104]; ours better on 6 of 8 fires. PyreCast p50 does not beat the buffer (pooled -0.057 [-0.125, +0.151]).
- Each model's own threshold, pooled: ours recall 0.271, precision 0.103, IoU 0.081 (area ratio 2.6); PyreCast p50 recall 0.181, precision 0.090, IoU 0.064 (ratio 2.0); p70 recall 0.260, IoU 0.067 (ratio 3.1).
- Caveats: n = 8, one day, preliminary; many PyreCast runs were first archived hours after our issue time (treated as available, favours PyreCast), but their runs start up to 15.5 h earlier from their own (satellite-seeded) footprint, while ours starts from the FEDS perimeter at issue, which is also the truth's baseline (favours ours); PyreCast's ensemble percentiles are separate weather draws, not nested. Suppression is in the truth for both.

### 38. 2026-11-15 — Head-to-head vs PyreCast, three issues pooled (Aug 12, 13, 14 12Z), n = 33 fire-days
- What: entry 37's frozen pipeline, unchanged, on two more issues (manifests `data/h2h/manifest_2026081{2,4}.json`, frozen before any run: 21 and 28 matched fires; Hyak jobs 483248/483249, retry 483423 of 12 tasks that failed on infrastructure: file race in the shared HRRR cache, build errors; retried before any per-fire inspection of those fires). FEDS fetcher now pages on HTTP 500 (`feds_to_earth_json.py`). `data/h2h/results_pooled_20260812_20260813_20260814.md`, paired bootstrap over fire-days.
- Manifest 77 fire-days, scored 33 (excluded: no FEDS perimeter at T+12 h, our run failed by rule (no VIIRS hot cells) or 4 still failing, no burnable growth).
- Ranking at equal area, pooled / per-fire mean: ours 0.328 / 0.278; buffer 0.267 / 0.179; PyreCast p50 0.262 / 0.193. Ours - PyreCast p50: pooled +0.066 [-0.001, +0.143], per-fire mean +0.086 [+0.042, +0.131]; ours better on 25 of 33 fire-days (5 worse, 3 ties). Ours - buffer pooled +0.061 [+0.012, +0.143]. PyreCast p50 is level with the buffer.
- Own calibration, pooled: ours recall 0.487, precision 0.169, IoU 0.143 (area ratio 2.9); PyreCast p50 recall 0.224, precision 0.157, IoU 0.102 (ratio 1.4); p90 recall 0.41 at ratio 3.6.
- Reading: on the same fires, truth and valid time, our 12 h forecast locates growth better than PyreCast's archived operational forecast on most fire-days; the per-fire mean difference is clear, the pooled one borderline (CI touches 0).
- Caveats: three consecutive days, overlapping fires (not independent); PyreCast runs start up to ~15 h before our issue from their own footprint while ours starts from the FEDS perimeter at issue (the truth's baseline), which favours ours; many PyreCast runs were archived after our issue time (treated as available), which favours theirs; FEDS large-fire collection only; suppression in the truth for both.

### 39. 2026-11-24 — Persistence sizing: how much from the fire's last ~24 h of FEDS growth, where from ELMFIRE (`scripts/persist_size.py`)
- What: post-processing only, no new runs. Area N = alpha x (burnable cells in P_k - P_j) / hours x 12 h, P_k the latest FEDS perimeter at or before issue, P_j the latest >= 18 h before it; predicted growth = the first N burnable cells outside the start ordered by ELMFIRE arrival (reached in 12 h), then distance. Nothing sized or limited from the truth. No P_j: fall back to the plain run.
- Selection (Aug 2, where_skill primary + dev, n = 30, in-sample): a first version used the last two perimeters (often 00Z -> 12Z, i.e. night) and chose alpha = 3 at the grid edge; switched to the >= 18 h window and widened the grid after seeing only Aug 2. Pooled growth IoU by alpha 0.5..8: 0.104 / 0.121 / 0.131 / 0.151 / 0.155 / **0.158 (3)** / 0.149 / 0.117 / 0.094. Frozen in `data/persist_size/rule.json`, then test days scored once.
- Test (`data/persist_size/results.md`), pooled IoU / recall / precision / area ratio median, mean IoU:
  - Aug 3-5, n = 97 (6 fallback): plain run 0.153 / 0.388 / 0.201 / 2.89, 0.161; persist 0.150 / 0.377 / 0.199 / 1.71, 0.162; oracle area 0.182 / 0.309 / 0.309 / 1.00, 0.206. Mean IoU persist - plain +0.001 [-0.020, +0.023], better 46 / worse 44.
  - Aug 12-14 (PyreCast set), n = 33 (1 fallback): plain 0.143 / 0.487 / 0.169 / 3.42, 0.131 (matches entry 38); persist 0.155 / 0.521 / 0.181 / 2.93, 0.152; oracle 0.196 / 0.327 / 0.327 / 1.00, 0.176. +0.021 [+0.001, +0.043], better 21 / worse 9.
- Sizing alone (no new choices): Spearman of predicted area with observed growth, persistence 0.63 vs ELMFIRE reach 0.52 (Aug 3-5), 0.61 vs 0.42 (Aug 12-14); median |log ratio| 0.81 vs 1.07 and 0.90 vs 1.26.
- Reading: persistence predicts how much better than ELMFIRE's own reach, but that does not turn into IoU: overall area is unchanged (pooled ratio ~1.9 / 2.9 both), and where persistence asks for more than ELMFIRE reaches the extra cells are picked by distance. Not adopted as the default; a tie on the larger set, a small gain on the smaller. The oracle row (+0.03-0.05 IoU) is the headroom if area were known.
- Caveats: alpha = 3 means the next 12 h burned ~3x the recent average rate on Aug 2, partly because the scored sets keep only fires with observed growth (selection); fire-days are not independent; FEDS 12Z snapshots are often missing, so windows vary (18-36 h); FEDS edges ~375 m.

Also checked (no change made): the 59 multi-day/h2h fire-days dropped for "no associated VIIRS hot cells in 6 h before issue" are mostly absent from the +12 h FEDS snapshot or have no perimeter there (55); the 4 scoreable ones grew 0.2-1.2 km2 vs 6.1 km2 mean (median 1.3) for the fire-days that ran. The exclusion drops quiet fires, not missed growth.

### 40. 2026-11-24 — Persistence picks the ensemble member (`scripts/persist_member.py`)
- What: post-processing only. Entry 39's target area (alpha x last ~24 h FEDS burnable growth rate x 12 h) chooses which of the 11 frozen worst-case members (adj1, wind dir +-20 deg x speed 0.75/1/1.25, dead moisture +-2) supplies "where": the member whose 12 h reach is closest in |log| ratio; mode 'pick' = its reach as is, 'pick_cut' = its arrival order cut/extended (then distance) to the target. Idea: when more area is needed, take it from faster physics, not from distance.
- Selection (Aug 2 multiday uncontained set, n = 31, in-sample; plain adj1 pooled IoU 0.109): pick 0.110-0.119 for every alpha; pick_cut 0.118 / 0.115 / 0.123 / **0.136 (alpha 1.5)** / 0.135 / 0.121 / 0.105 / 0.079 / 0.061 (alpha 0.5..8). The Aug 2 folders also hold two older members (adj0.5, adj1-wind0.7) absent on Aug 3-5; they were left out before freezing (a first selection run with them chose the same rule). Frozen in `data/persist_member/rule.json`.
- Test, Aug 3-5, n = 97 (same fire-days as entry 39; `data/persist_member/results.md`), pooled IoU / recall / precision / area ratio, mean IoU: plain 0.153 / 0.388 / 0.201 / 1.93, 0.161; persist_size 0.150 / 0.377 / 0.199 / 1.90, 0.162; **persist_member 0.157 / 0.268 / 0.274 / 0.98, 0.157**; oracle area 0.182 / 0.309 / 0.309 / 1.00, 0.206. Mean IoU persist_member - plain -0.004 [-0.024, +0.017] (better 47 / worse 41). Not testable on Aug 12-14 (adj1 only).
- Members picked: moist+2 (the slowest) 60 of 91, others <= 8 each: in practice "use a slower member and cut it", i.e. a size fix, not a shape choice.
- Reading: the area is now right on average (ratio 0.98) and precision rises (0.20 -> 0.27), but recall falls by the same proportion and IoU is unchanged. With the exact area the same ordering reaches 0.206 mean IoU, so the per-fire size error (typical factor ~2.2, entry 39) costs about as much as the over-area did. Sizing by recent growth, as post-processing, is exhausted on these data; not adopted.
- Caveats: one selection day; fire-days not independent; the member grid is narrow (entry 34); FEDS edges ~375 m.

### 41. 2026-11-24 — Does the worst case catch the big, unpredictable fire-days? (`scripts/worstcase_tail.py`, evaluation only)
- What: the frozen entry-35 worst case (`data/worstcase3/calibration.json`, unchanged) applied to held-out issues and graded on capture of FEDS +12 h burnable growth. First real-area test on Aug 3-5 (entry 34 used oracle areas). Groups fixed before any capture was computed: all; big = top 10% of fire-days by observed growth; surprise = top 10% by observed growth / G(size) (the size law). Aug 3-5: 97 fire-days, earliest arrival over 11 members; Aug 12-14: 33, adj1 only. `data/worstcase_tail/results.md`, `rows.csv`.
- Aug 3-5, pooled capture worst case / plain 12 h reach; share of fire-days with worst-case capture >= 80%; worst-case area per observed km2:
  - all: 0.806 / 0.296; 87%; 25x
  - big (n = 10, 66% of all growth): 0.747 / 0.201; 70%; 13x. Misses: 65395 Aug 5 (128 km2, 5.9x the size law) 0.59, 63374 Aug 3 (73 km2) 0.51.
  - surprise (n = 10): 0.619 / 0.264; 20%; 5x. 7 of 10 are small fires (0.15-8 km2) growing 2-50x the size law; worst-case areas 1-15 km2 (sized by fire size) capture 0.10-0.87.
  - rest (bottom 90%): 0.918 / 0.479; 89%; 49x.
- Aug 12-14 (slow days, 78 km2 total growth): 0.991 capture all, 0.984 big, 0.979 surprise, at 82x the observed area.
- Reading: the worst case holds its 80% target on held-out days (0.806 pooled) and is much safer than the plain run everywhere (big days 0.75 vs 0.20). Its weak spot is exactly the "unpredictable" case: small fires that blow up, because the area is tied to current fire size (a 0.15 km2 fire gets ~1 km2), and the single largest runs on large fires (0.5-0.6 capture with 780-860 km2 marked, i.e. the growth went where neither arrival nor distance ranked it early). Elsewhere it is very generous (49x area on the ordinary 90%, 82x on Aug 12-14).
- Not changed. Candidate fix for later: an area floor or a recent-growth term (A = max(m G(size), k x recent growth), entry 39's persistence ranks area better than size alone). Aug 3-5 have now been looked at for these groups, so such a rule needs fresh issue days (e.g. Aug 6-11) for its test.
- Caveats: 10 fire-days per tail group; small-fire growth is near FEDS's 375 m resolution (a 0.15 km2 fire is about one VIIRS pixel), so part of the "surprise" is perimeter noise; fire-days not independent; Aug 12-14 lacks members.

### 42. 2026-11-24 — Recent-growth worst case, tested once on fresh days Aug 6-7 (`scripts/worstcase_tail.py freeze|test`)
- What: entry 41's candidate. A' = max(A_entry35, k x rate x 12 h), rate = persist_size.rate_cells_h (last ~24 h FEDS burnable growth), same cell order (earliest arrival over the 11 members, w = 1). k = 6.50 = q90 of observed growth / (rate x 12 h) over the Aug 2-5 fire-days (n = 116, 11 without a rate), frozen in `data/worstcase_tail/rule.json` before any Aug 6-7 run.
- New runs: Aug 6-7 12Z multiday ensemble (11 members), run locally (Tillicum's proxy blocks LANDFIRE): 123 fire-days, 86 complete, 25 "no associated VIIRS hot cells", 12 "no FEDS start". `data/multiday/manifest_0607.json`; where_skill manifests 35 + 36 primary; 71 uncontained fire-days with observed growth scored. `data/worstcase_tail/results_0607.md`, `rows_0607.csv`.
- Aug 6-7 (scored once), pooled capture entry 35 -> A'; share >= 80%; area per observed km2 (plain 12 h reach in brackets):
  - all (n = 71, 711 km2): 0.784 -> 0.802; 87% -> 89%; 18.4x -> 18.5x [0.294]
  - big (n = 8, 63% of growth): 0.695 -> 0.722; 38% -> 50% [0.193]
  - surprise (n = 8): 0.624 -> 0.665; 50% -> 63% [0.174]
  - rest: 0.937 -> 0.940
- A' changed the area on only 4 of 71 fire-days; almost all of the gain is one fire (69004 Aug 7, medium, 61 km2, grew 53 km2: 0.58 -> 0.81 for 1.8x the area). The other surprise misses had no rate (69004 Aug 6, 0.38; 63368 Aug 6, 0.59: no FEDS perimeter >= 18 h earlier) or a recent rate far below what came (63369 Aug 7, large, 163 km2 in 12 h vs 17 km2 recent: 0.63).
- Reading: entry 35 holds ~80% on fresh days again (0.784). The recent-growth term is cheap (+0.6% area) and helped where it fired, but it fires rarely and the fresh-day evidence is one fire. Direction consistent, not conclusive; not adopted as the default yet. The remaining tail misses are fires with no history (new or newly mapped) and step changes in behaviour that no persistence term sees.
- Caveats: 8 fire-days per tail group, 4 changed fire-days; fire-days not independent (69004 is in both days); FEDS edges ~375 m.

### 43. 2026-11-25 — Learned per-cell order (where, not how much) (`scripts/cell_rank.py`)
- Why: entries 24, 39, 40 fixed area without IoU gain; even the true area with the current order gives mean IoU ~0.21, so the limit is which cells. A learned score replaces "earliest ensemble arrival, then distance" inside a truth-free domain (first max(2 x A_entry35, any-member 12 h reach) cells of the current order); the rest keeps the current order. Areas unchanged.
- Features: ensemble earliest arrival, share of members reaching in 12 h, adj1 arrival, distance to start (km, and / sqrt(size)), distance to VIIRS hot cells of the 12 h before issue (frames filtered to <= issue: the observed files also hold later frames), distance to the last ~24 h of FEDS growth and cos angle to its direction (`persist_size.recent_perims`, refactored out of rate_cells_h, same numbers), FBFM40, slope, canopy cover, log size, log recent rate. Label: FEDS +12 h, burnable. LightGBM binary, fixed parameters chosen before any result (31 leaves, 300 rounds, lr 0.05), each fire-day weight 1.
- Aug 2-7 out-of-fold (5 folds grouped by fire id; 198 fire-days; in-sample days, no tuning; `data/cell_rank/results_cv.md`). Mean / pooled growth IoU, current -> learned:
  - at the adj1 reach area (a best guess with no new sizing): 0.150 -> 0.180 / 0.134 -> 0.174; diff +0.029 [+0.020, +0.039], better 149, worse 33
  - at the true area (ceiling): 0.205 -> 0.253 / 0.195 -> 0.259; +0.048 [+0.032, +0.064]
  - worst case at entry-35 area, pooled capture: all 0.843 -> 0.884 (>= 80%: 86% -> 92%); big 0.783 -> 0.833 (55% -> 80%; +0.084 [+0.032, +0.140]); surprise 0.738 -> 0.767 (+0.020 [-0.025, +0.064]).
- Gain importance: distance to recent FEDS growth 0.27, log rate 0.20, distance to recent hot cells 0.14, log size 0.13, growth-direction cos 0.09, distance 0.07; ELMFIRE arrival features together ~0.03. Reading: the fire's own recent activity (where it just grew, where it is hot now) says where better than the physics members do; ELMFIRE mainly sets the domain and the size law.
- Self-check: the current-order worst case reproduces worstcase_tail's Aug 6-7 hits exactly on all 71 fire-days.
- Frozen 2026-11-25T10:53Z (`data/cell_rank/model.txt`, `rule.json`, trained on all Aug 2-7) before any Aug 8-11 run was looked at; test pending. Caveats: one fire inspected while designing features (69004 Aug 7); fire-days not independent within a day (shared weather); FEDS edges ~375 m; the surprise group is not clearly helped.

### 44. 2026-11-25 — Fresh test days Aug 8-11: learned cell order (entry 43) and recent-growth worst case (entry 42), each scored once
- Runs: Aug 8-11 12Z multiday ensembles (11 members), local; manifest frozen first (`data/multiday/manifest_0811.json`, 287 tasks; earlier manifests checked unchanged by md5): 172 complete, 61 "no associated VIIRS hot cells", 54 "no FEDS start". gridMET fm100 tifs for Aug 7-10 built (`gridmet_fm100_tif.py`). where_skill manifests 35/37/35/33 primary -> 140 uncontained fire-days with growth. Fix on the way: `persist_size.fires_for` sent every Aug 1x date to the h2h results; now only >= Aug 12.
- Learned order (frozen model, `data/cell_rank/results_0811.md`), current -> learned:
  - at the adj1 reach area: mean IoU 0.125 -> 0.153 (+0.028 [+0.019, +0.038], better 101, worse 25), pooled 0.128 -> 0.153. Same gain as out-of-fold on Aug 2-7 (+0.029): it holds.
  - at the true area: mean 0.189 -> 0.214 (+0.025 [+0.008, +0.042]), pooled 0.200 -> 0.234 (cv was +0.048: about half survives).
  - worst case at entry-35 area, pooled capture: all 0.799 -> 0.822 (+0.006 [-0.012, +0.022] per fire-day); big 0.697 -> 0.720 (+0.034 [-0.044, +0.102]); surprise 0.611 -> 0.598 pooled (+0.019 [-0.050, +0.076] per fire-day). Not significant; no sign of harm.
- Recent-growth worst case (k = 6.50 frozen, `data/worstcase_tail/results_0811.md`): pooled capture all 0.803 -> 0.823 at +1.0% area; big 0.705 -> 0.731; surprise 0.611 -> 0.659. Changed 11 of 140 fire-days, gain 18.6 km2 mostly from 3 fires (6.7, 6.7, 3.4 km2), no fire worse. With Aug 6-7 (0.784 -> 0.802, 4 changed): two fresh sets agree, gain ~+0.02 capture for ~1% area.
- Reading: the learned order is a real best-guess improvement (+0.03 mean IoU, ~+20% relative, on 266 fresh-or-OOF fire-days), and the recent-growth area term is a small consistent worst-case gain. Neither hurts the tail. Candidates for adoption: learned order for the best guess; recent-growth area for the worst case; learned order inside the worst case is neutral-to-positive. The combination (learned order + recent-growth area) is untested.
- Caveats: fire-days within a day share weather; groups of 14; Aug 8-11 used once each for both rules; FEDS edges ~375 m.

### 45. 2026-12-15 — Adopted entries 43-44 in the demo export (Aug 2 fires; Aug 14 pending)
- Most likely ("lower") for the 73 Aug 2 fires: area = ELMFIRE adj1 12 h reach (as entry 43's "plain" area), cells = frozen learned order (`cell_rank.learned_mask`); cells adj1 also reaches keep its arrival time, the rest arrive at 12 h (so the 3/6/12 h bands remain). The previous lower used the growth-model area (entry 24); the +12 h area on the map therefore changed. `scripts/best_guess_export.py aug2`.
- Worst case ("upper"): A' = max(A_entry35, 6.50 x recent rate x 12 h) (entry 42 rule); enlarged for 8 of 73 fires; cell order unchanged. `worstcase_calibrate.py export` (WORSTCASE_W=1.0 WORSTCASE_OUT=data/worstcase3).
- Aug 2 is in the frozen model's training days, so the Aug 2 demo uses the same recipe (features, parameters, rounds) retrained on Aug 3-11 (308 fire-days, `data/cell_rank/model_no_aug2.txt`): the demo best guess has not seen those fires' outcomes. Scoring and the Aug 14 demo use the frozen model (`model.txt`). The out-of-sample evidence is entry 44.

### 46. 2026-12-15 — PyreCast head-to-head with the learned order (Aug 12-14, scored once) (`h2h_score.py --learned`)
- Runs: the 10 extra worst-case members for the Aug 12-14 h2h fires, local. The h2h cases came back from Hyak without fire-state.tif / wx, and build_fire_case skips step 3 when fire-observed.json exists, so state tifs were rebuilt per fire with fire-observed.json set aside and restored unchanged (regenerated state grid identical in shape/bounds to a local case). 58 complete, 18 no VIIRS hot cells, 1 no FEDS start; all scored fire-days have 11 members. The rerun also produced a first adj1 for 63374 Aug 14, so 34 fire-days are scored here (committed entry 38: 33); the committed results files are untouched.
- Arm "learned" = frozen cell_rank model (trained Aug 2-7; Aug 12-14 never used), adj1 12 h area, same truth/candidates/pooling as h2h_score; rank arm = its first N cells (cells outside the h2h candidate set count as misses, a slight handicap). `data/h2h/results_pooled_learned_20260812_20260813_20260814.md`.
- Rank recall at equal area, pooled / macro: ours (adj1) 0.327 / 0.272, learned 0.354 / 0.293, PyreCast p50 0.261 / 0.187, buffer 0.266 / 0.174. Learned - ours +0.027 [-0.025, +0.086] pooled, +0.022 [-0.016, +0.061] macro (P better 0.84). Learned - PyreCast p50 +0.093 [-0.002, +0.202] pooled, +0.106 [+0.048, +0.167] macro (ours - p50: +0.066, +0.085).
- Threshold (own area): IoU pooled ours 0.120 -> learned 0.129, macro 0.127 -> 0.143; recall 0.488 -> 0.519 at the same area ratio 3.56. PyreCast best IoU (p70) 0.107.
- Demo fire 64659 Aug 14: rank recall 0.60 -> 0.70 (p50 0.17); own-area recall 0.85 -> 1.00, IoU 0.251 -> 0.310. Its map now shows the learned order (`best_guess_export.py aug14`, frozen model).
- Reading: the third fresh set agrees in sign with entries 43-44 (smaller and not significant on 34 fire-days); the margin over PyreCast widens. Caveats: 34 fire-days over 3 days; slow days (entry 41); one fire-day added vs entry 38.

### 47. 2026-12-15 — Learned growth area (`scripts/area_learn.py`), out-of-fold on Aug 2-14; frozen, untested
- Model: ridge (alpha 1, standardised) on log(n_obs+1) of 11 truth-free per-fire-day features (log size, log recent rate + has_rate, log n_plain, log cells any member reaches, log mean member reach, log n_dom, log hot cells within 1 km, share of domain within 1 km of hot cells, median distance to recent growth, log expected area = sum of the cell model's probabilities over the domain). N = clip(exp(pred)-1, 1, n_cand), taken from the learned cell order. Configurations tried: 2 (target abs vs ratio to n_plain; picked abs by OOF log-RMSE 1.396 vs 1.398, not by IoU). No other tuning.
- Everything out of fold (OOF; the days are development days, not fresh): cell scores and area model both use cell_rank's 5 folds grouped by fire id (seed 0). Self-check: the OOF plainA arm reproduces `cell_rank` rows_cv.csv lrn_plainA_hits on all 198 Aug 2-7 fire-days.
- Aug 2-11 (338 fire-days, OOF), mean / pooled IoU: plainA 0.169 / 0.163 (area ratio pooled 1.80, median 3.19); learnedArea 0.183 / 0.154 (0.58, 0.84); persist (entry 39, learned order) 0.189 / 0.191 (2.17, 2.25); oracle 0.236 / 0.241. learnedArea - plainA +0.014 [+0.002, +0.026], better 162 worse 166; persist - plainA +0.020 [+0.010, +0.030]; learnedArea - persist -0.006 [-0.016, +0.005].
- Aug 12-14 (33 fire-days, OOF, used once before in entry 46): plainA 0.153, learnedArea 0.167 (+0.015 [-0.015, +0.045]), persist 0.173, oracle 0.198.
- Reading: the learned area clears the up-front bar (mean IoU above plainA, CI excludes 0 on Aug 2-11) but only just, wins on mean not pooled IoU (it under-sizes big fires: pooled ratio 0.58), and persistence sizing with the new order is at least as good (+0.020, and best pooled). So the area headroom (0.17 -> 0.24) is mostly still open; area is hard from these features.
- Frozen 2026-12-15 (`data/area_learn/model.json`, `rule.json`, trained on all Aug 2-14 fire-days) before any test; no `test` run. Caveats: same fire on several days; days share weather; log_exp for training rows is OOF, at test it comes from the frozen cell model.

### 48. 2026-12-15 — Screening tests on dev days Aug 2-14 (not a test) (`scripts/screen.py`, `data/screen/results.md`)
- What / why: four cheap checks on existing outputs (no new ELMFIRE runs) to decide what is worth freezing before the Aug 15-30 test. Everything is development / out of fold on Aug 2-14 (371 uncontained-set fire-days, same sets as entries 44-47); CIs are paired bootstrap 95% by fire-day. Nothing frozen, Aug 15-30 not read.
- 1. Area blend (OOF learnedArea, entry 47 folds). Aug 2-11 (n = 338) mean / pooled IoU: plainA 0.169 / 0.163, learnedArea 0.183 / 0.154, persist 0.189 / 0.191, geo = sqrt(persist x learnedArea) 0.199 / 0.194 (area ratio 1.08 vs persist 2.17), persist with learnedArea fallback 0.189 / 0.193. geo - plainA +0.030 [+0.019, +0.041]; geo - persist +0.010 [+0.004, +0.016]; fallback - persist +0.000 [-0.001, +0.001] (only 14 of 371 fire-days have no rate: nothing to gain). Aug 12-14 (n = 33): geo 0.183 vs persist 0.173 (+0.009 [-0.008, +0.027]) vs plainA 0.153 (+0.030 [+0.011, +0.051]).
- 2. Worst-case floor A'' = max(A', n_plain), current cell order. A' < n_plain on 18 of 371 fire-days. Pooled capture 0.857 -> 0.863; per fire-day +0.003 [+0.001, +0.006] (11 better, 0 worse); big-growth top 10% 0.816 -> 0.823; area per observed cell +2.7 (all of it on a few small-growth days). Floor at the persist n: +0.001, 3 fire-days. Negligible either way.
- 3. Leave-one-day-out for the cell order, mean IoU at plainA n, held-out Aug 3-14 (341 fire-days). Train on all other days excluding the held-out day's fires 0.159; earlier days only (same exclusion) 0.153; earlier days with the same fires allowed 0.169. More days, fires excluded: +0.006 [+0.002, +0.011], but +0.014 [+0.006, +0.022] on Aug 3-7 and -0.001 [-0.003, +0.002] on Aug 8-14 (the gain is in the first days, when training data is thinnest). Having the fire's own earlier days is worth +0.017 [+0.012, +0.022] (versus excluding them): the fire's own history matters more than the number of other fires.
- 4. Ablation (5-fold OOF by fire, Aug 2-14, 371 fire-days, mean IoU at plainA n): full 0.168; without toa_min_h and frac_reach 0.167 (-0.001 [-0.002, +0.000]); also without toa_adj1_h 0.167 (-0.001 [-0.002, +0.001]). Caveat: the domain and the area n still come from ELMFIRE, so this says the per-cell ensemble features add little on top of distance, hot cells and growth, not that ELMFIRE is unneeded.
- Reading: only test 1 shows a candidate (geo blend, +0.010 over persist, CI excludes 0 on Aug 2-11; both inputs are already frozen). Tests 2 and 4 are null. Test 3: retraining on Aug 2-14 should help a little for early-window fires, and the self-history effect suggests keeping each fire's earlier days in training. Caveats: same fires on several days and shared weather; the blend was picked from 2 variants after seeing the Aug 2-11 persist/learnedArea gap (the Aug 12-14 gain is smaller and not significant); rerunning the OOF pipeline gave learnedArea n differing on 70 of 371 fire-days from rows_cv.csv (LightGBM run-to-run), arm means identical to entry 47.
- Frozen 2026-12-15 for the one-time Aug 15-30 test, before any of those runs finished: the geo blend (`data/area_learn/blend.json`), as a fifth arm next to plainA, learnedArea, persist and oracle. Nothing else from this entry is adopted.

### 49. 2026-12-15 — Daily-retrained cell order: dev check on Aug 8-14; rule frozen for Aug 15-30 (`cell_rank.py daily`, `test-daily`)
- What: an expanding-window version of the learned cell order (entry 43). For issue day D the LightGBM is retrained with the exact recipe of `data/cell_rank/model.txt` (same features, domain, labels, sampling, weights, 300 rounds) on all labelled uncontained fire-days with issue day < D, including the same fire's earlier days. This is operationally legitimate: day D-1's +12 h truth is known before D 12Z. Day D or later is never in training (asserted in code). Models go to `data/cell_rank/daily/model_YYYYMMDD.txt`; `test-daily` scores frozen vs daily at the same area (plainA n).
- Why: entry 48 test 3 suggested more days help early-window fires and that a fire's own earlier days matter (+0.017 [+0.012, +0.022]).
- Development check (Aug 8-14, n = 173 fire-days; these days were already used as tests in entries 44-46, so this is development, not a test). Training sizes 198 (Aug 8) to 359 (Aug 14) fire-days. Mean IoU at plainA n: current order 0.127, frozen model.txt 0.152, daily 0.154. Daily - frozen mean +0.002 [-0.000, +0.005] (58 better, 47 worse); pooled 0.153 -> 0.155, +0.002 [-0.002, +0.007]. Null within noise: the frozen model (Aug 2-7 only) is already close, and Aug 8-14 had few extra days to add.
- Determinism: daily models use the same PARAMS (seed 0, 4 threads) plus `deterministic=True, force_row_wise=True`, which only removes run-to-run variation (entry 48 saw it). The frozen model.txt was trained without them, so frozen vs daily differs by that too, expected to be tiny.
- Frozen regardless of the dev result: rule in `data/cell_rank/daily_rule.json`. One-time test on Aug 15-30 compares daily with frozen model.txt, mean and pooled IoU, paired bootstrap by fire-day. Aug 15-30 not read or scored here.
- Caveats: same fires recur across days with shared weather, so the bootstrap by fire-day is somewhat optimistic; the dev days overlap earlier tests; any gain is expected only where training data is thin, which fades as days accumulate.

### 50. 2026-12-15 — Tighter worst-case area: dev results; rule frozen for Aug 15-30 (`scripts/worstcase_v2.py`, `data/worstcase_v2/`)
- What / why: the worst case (A' = max(A_entry35(size), k x rate x 12 h), entries 35 and 42) holds ~80%+ pooled capture but marks ~19x the observed growth (68x on Aug 12-14) because its area follows fire size. Candidates replace the area with c x a most-likely n: n_geo = sqrt(n_persist x n_learnedArea) (entry 48 blend), n_persist, n_learnedArea (out of fold), or max(c1 n_geo, c2 A_entry35) with c2 on a grid 0.02-1; cell order current (earliest arrival, then distance) or learned (cell_rank). Constants fitted on Aug 2-11 (n = 338), checked on Aug 12-14 (n = 33); both development days (the latter used before in entries 46-48), uncontained fire-days, same sets as entries 47-48; cell scores and learnedArea out of fold. Paired bootstrap 95% by fire-day. `data/worstcase_v2/results_dev.md`. Aug 15-30 not read.
- Baseline A' (current order), Aug 2-11: pooled capture 0.852, mean per fire-day 0.942, big (top 10% growth) 0.808, surprise (top 10% growth / size law) 0.752, area 19.0x observed pooled, 32x median. Aug 12-14: 0.988 at 68x (median 80x). With the learned order only (same area): 0.873 (+0.020 [+0.001, +0.042]) on Aug 2-11, 0.973 on Aug 12-14.
- Fitted to the same pooled capture as A' (0.852) on Aug 2-11, then checked on Aug 12-14 (pooled capture; big; surprise; area pooled / median):
  - geo, current order (c = 12.4): 0.852; 0.833; 0.870; 13.4x / 16x. Check: 0.881; 0.871; 0.972; 18.9x / 21x.
  - **geo, learned order (c = 8.63): 0.852; 0.817; 0.802; 9.3x / 11x.** Check: 0.880; 0.843; 0.973; 13.1x / 15x. Mean per fire-day 0.881 (A' 0.942).
  - persist (c = 7.57): area 16.4x; learnedArea (c = 23): 13.4x. Both current order. Floor term max(c1 n_geo, c2 A_entry35): the grid chose the smallest c2 (0.02) every time, i.e. no floor; identical area to plain geo.
  - Differences vs A' on Aug 2-11, geo learned order: area ratio -9.7 [-13.4, -6.9]; pooled capture +0.000 [-0.047, +0.049] (fitted to be equal). Check Aug 12-14: capture -0.107 [-0.219, -0.026], area -55 [-113, -28].
- Fitted to 80% pooled instead: geo learned order c = 6.42, area 6.9x / 8.3x, but big 0.757 and surprise 0.74 fall below A' (0.808, 0.752) and Aug 12-14 capture is 0.83; so not chosen. The fix is area, not capture: all geo/persist/learnedArea rules at 80% have area 7-11x.
- Reading: about half the area at equal pooled capture (19x -> 9.3x pooled, 32x -> 11x median on Aug 2-11; 68x -> 13x on Aug 12-14), with big-growth capture a point higher (0.817 vs 0.808) and surprise a point better in-fit but not different (0.802 vs 0.752; no CI computed for the groups, 34 fire-days each). The costs: mean per fire-day capture falls (0.942 -> 0.881; A' is near-certain on small and slow days by being very generous) and the fraction of fire-days >= 80% falls (0.89 -> 0.81); capture on slow days falls 0.988 -> 0.880 (CI excludes 0). No size-law floor helps. Not the 25x -> 2-3x the target hoped for: the most-likely area is itself uncertain (learnedArea log-RMSE 1.4), so a 80-85% cover needs ~9x of it.
- Frozen (`data/worstcase_v2/rule.json`, 2026-12-15, refit on Aug 2-14, in-sample, n = 371): n = round(8.838 x n_geo), cells in the learned order (cell_rank, frozen model.txt for the test). Target = A' pooled capture on Aug 2-14. In-sample: pooled 0.857 (A' 0.857), big 0.828 (0.816), surprise 0.785 (0.740), mean per fire-day 0.883 (0.947), area 9.6x pooled / 11.7x median (A' 20.6x / 34.8x).
- One-time test on Aug 15-30: `uv run scripts/worstcase_v2.py test ISSUE... ` (e.g. 2026-08-15T12:00 ...) scores A' vs the rule, writes `results_<days>.md`. Smoke-tested on Aug 14 (development, output deleted).
- Caveats: same fires recur across days with shared weather (bootstrap by fire-day is optimistic); Aug 12-14 is a small, slow set; fit used OOF cell scores and learnedArea, the test uses the frozen models (slightly different noise); entries 41-42's worst-case sets used 11 members for the current order, here the order and A' come from cell_rank's stored features (same as entry 48 test 2); the 80% vs 0.852 target choice was made after seeing both rows on dev days.
- 2026-12-16 review fixes, before any Aug 15-30 result was read: `persist_size.fires_for` sent every issue >= Aug 12 to the h2h fire lists (only Aug 12-14 exist), so the test could not start; it now uses where_skill manifests for Aug 15-30, as for Aug 3-11. `area_learn.py test` now scores the frozen geo blend as the fifth arm (it was missing). Scoring order pinned in `data/multiday/score_1530.sh`.

### 51. 2026-12-16 — Control run only vs 11-member ensemble (dev, Aug 2-14) (`scripts/ensemble_ablation.py`, `data/screen/ensemble/results.md`)
- What / why: can the 11-member ELMFIRE ensemble be dropped for the adj1 control alone (~10x cheaper per forecast)? Entry 48 test 4 removed only the per-cell ensemble features; the ensemble also sets the cell_rank domain and the worst-case cell order. Here all three use adj1 only (the first run dir): domain = max(2 x A_entry35, adj1 reach), order = adj1 arrival then distance, cell model without toa_min_h and frac_reach (features rebuilt for all 371 fire-days, `data/screen/ensemble/feat/`). Development, not a test: Aug 2-14, 371 uncontained fire-days (same sets as entries 47-48), cell scores and learnedArea out of fold (5 folds by fire, same as entries 43-50), paired bootstrap 95% by fire-day. Aug 15-30 not read. The ensemble arm re-runs the current OOF pipeline (plainA hits differ from screen rows_t1.csv on 4 of 371, LightGBM run-to-run as in entry 48).
- Most-likely (adj1 only - ensemble), learned order: plainA n mean IoU 0.168 vs 0.168, -0.000 [-0.001, +0.001]; pooled 0.163 vs 0.163, +0.000 [-0.003, +0.003]. Geo-blend n (each pipeline's own learnedArea): mean 0.199 vs 0.198, +0.001 [-0.001, +0.002]; pooled 0.192 vs 0.194, -0.002 [-0.005, +0.001]. Fire-days with observed growth outside the domain: 37 (adj1) vs 44.
- Worst case at the same area (n from the current pipeline, so only the order differs):
  - A' (pooled 0.857 for the current order): adj1 arrival-then-distance vs ensemble arrival-then-distance, pooled capture +0.001 [-0.004, +0.005]; mean per fire-day +0.005 [+0.002, +0.009]; big (top 10% growth, n = 38) -0.001 [-0.007, +0.006]; surprise (n = 38) -0.002 [-0.010, +0.006]. Learned order: adj1-only 0.877 vs ensemble 0.876 pooled (big 0.836 vs 0.833, surprise 0.750 vs 0.749).
  - Entry-50 rule (n = 8.838 x n_geo, 9.6x area), vs the current rule (ensemble learned order, pooled 0.857, mean 0.883, big 0.828, surprise 0.785): adj1-only learned order pooled +0.000 [-0.003, +0.003]; mean per fire-day -0.001 [-0.007, +0.004]; big +0.001 [-0.003, +0.005]; surprise -0.001 [-0.006, +0.006]. With its own n_geo: pooled -0.002 [-0.005, +0.002], area unchanged (9.6x). The adj1 arrival-then-distance order at this area is clearly worse (pooled -0.066 [-0.098, -0.040]), as is the ensemble's (-0.062): the learned order, not the ensemble, is what makes the tight rule work.
- Reading: on these days the ensemble adds nothing measurable to the most-likely forecast, to the worst-case order, or to the domain; every difference is within +-0.005 with CIs spanning 0 (the only nonzero ones are mean per fire-day at A', +0.005 in favour of adj1). Ensemble features were already near-null in entry 48 test 4; the domain and order were the remaining uses, and they are null too. Supports dropping the ensemble from the pipeline.
- Caveats: development days, fire-days and weather shared across days; ensemble members here are 11 variants of the same ELMFIRE model on the same inputs (not an independent weather ensemble), so the result is specific to this ensemble design; the frozen models for Aug 15-30 were trained with the ensemble features and are not changed; in 2 Aug 2 fire-days the ensemble members' extra t=0 cells change the start set and observed growth (e.g. map20260802-20036: 46 vs 70 cells), so the two pipelines grade slightly different truth there; the ensemble arm's learned order uses an OOF model, as in entry 50.
- Code note: `area_learn.oof_area` holds the shared OOF learnedArea step (`screen.t1` and `worstcase_v2.build_oof` now call it); `cell_rank.train` and `area_learn.oof_cell` take an optional feature subset (default unchanged); `screen.py` runs its tests only as `__main__`.

### 52. 2026-12-16 — Fresh test Aug 15-30 (343 uncontained fire-days), frozen rules of entries 47-50 scored once (`data/multiday/score_1530.sh`)
- Runs: 517 complete (20 download failures retried; 0 crashes left); fire-day sets from where_skill manifests as for Aug 3-11.
- Most-likely area, learned order, mean / pooled IoU: plainA 0.135 / 0.117, learnedArea 0.154 / 0.154, persist 0.154 / 0.170, geo blend 0.160 / 0.178, oracle 0.196 / 0.242. geo - plainA +0.024 [+0.014, +0.035]; geo - persist +0.006 [+0.002, +0.010] (dev said +0.010); learnedArea - plainA +0.019 [+0.007, +0.031]; learnedArea - persist +0.001 [-0.008, +0.009].
- Cell order at plainA n: physics order 0.113, frozen model.txt 0.135, daily-retrained 0.140; daily - frozen +0.005 [+0.003, +0.007] mean, +0.002 [+0.000, +0.003] pooled (dev was +0.002, CI touching 0).
- Worst case, A' vs entry-50 rule (8.838 x geo, learned order): pooled capture 0.857 -> 0.814 (-0.043 [-0.100, +0.006]); area / observed growth 44.9x -> 10.7x pooled (median 56.9x -> 12.7x); big-growth 0.788 -> 0.803; surprise 0.710 -> 0.782; but mean per-fire-day capture 0.957 -> 0.797 (-0.161 [-0.195, -0.127]) and fire-days >= 80% capture 93% -> 69%.
- Reading: all three frozen candidates held on fresh days. The geo blend is the best area; daily retraining is a small real gain. The new worst case keeps pooled capture above 80% and does better on the big and surprise fire-days at a quarter of the area, but misses more often on ordinary fire-days. Caveats: one season; same fires across days; the PyreCast comparison is not repeated here (no PyreCast archive for these days was fetched).

### 53. 2026-12-17 — Demo adopts the entry 47-52 rules; two worst cases shown (`best_guess_export.py aug2|aug14`, `scripts/demo_fit_no_aug2.py`)
- Most likely map (73 Aug 2 fires, Aug 14 fire 64659): area n = max(1, round(sqrt(n_persist x n_learnedArea))) (entry 48 blend), cells in the learned order, adj1 arrival times kept for the 3/6/12 h bands, 120 m smoothing as before. Checked: cells selected == n_geo on all 73 fires. Median most-likely area 1.18 km2 (sum 749 km2).
- Worst case, wide = the entry 45 A' file, unchanged (`*-upper.json`). Worst case, tight = n = round(c x n_geo) in the learned order, new `FIRE/2026-08-02T1200-upper_tight.json` (same schema, `bound.case = upper_tight`), referenced as `path_upper_tight` in `forecasts_bounds/index.json` (with `n_geo`, `n_tight`, `upper_tight_area_km2`). Median wide 17.0 km2 (sum 8360), tight 10.1 km2 (sum 6420).
- Out of sample for Aug 2 (as entry 45): cell order = `model_no_aug2.txt` (Aug 3-11; the daily retrain cannot apply on the first day, there is no earlier labelled day); learnedArea ridge refit on Aug 3-14 (341 fire-days, OOF cell scores for log_exp, same recipe, target kind from the frozen cv_summary) -> `data/area_learn/model_no_aug2.json`; tight constant refit on Aug 3-14, same target type as rule.json (A' pooled capture on those days, 0.835): c = 8.573 (frozen rule 8.838) -> `data/worstcase_v2/rule_no_aug2.json`. No frozen file was modified. Aug 3-14 included the cell model's own training days, so the constants are in-sample for those days; Aug 2 outcomes were not used anywhere.
- Aug 14 fire 64659: frozen area model + daily cell model `daily/model_20260814.txt` (trained on days < Aug 14); most likely area n 2665 cells (3.75 km2). It has no bounds files, so no worst cases are drawn for it.
- Tight larger than wide on 25 of 73 fires (48 tighter): mostly the largest fires (e.g. 65486 1404 vs 597 km2, 66433 1061 vs 515, 65395 913 vs 728) and several tiny fires where A' is small (67885 10.5 vs 0.61 km2; 66244 9.6 vs 2.6). On big fires the geo n is large because both persistence and learnedArea see a big rate; the wide rule is bounded by the size law. The Aug 15-30 averages (entry 52: 10.7x vs 44.9x pooled) do not hold per fire.
- UI: ops layer toggles "Worst case, wide (safer)" (dashed pink, as before) and "Worst case, tight (smaller)" (dotted amber); forecast details list both acreages; sw v71; dev-server serves `forecast_upper_tight`; technical page text updated with the Aug 15-30 numbers of entry 52.
- Caveats: the demo shows one season on one issue day; wide stays the default safe reading, tight misses more ordinary days (69% of fire-days at 80%+ capture vs 93%).
- 2026-12-17: overlays renamed "by fire size" / "by recent growth": the growth-based ("tight") case is larger than the size-based one on 54 of 343 fresh fire-days (16%) and 25 of 73 Aug 2 fires (fast growers), so "smaller" was misleading.
- 2026-12-17 review fix: the Aug 14 demo fire (64659) took its area from model.json, which was trained on Aug 2-14 and so saw that fire-day's outcome. It now uses the same recipe refit on Aug 2-13 (data/area_learn/model_before_aug14.json, demo_fit_no_aug2.py); cell order unchanged (daily model for Aug 14). Re-running demo_fit_no_aug2.py also reproduced the Aug 2 constant only approximately (c 8.559 vs committed 8.573: LightGBM run-to-run); the committed Aug 2 files were kept.

### 54. 2026-12-17 — Plan, frozen before scoring: head-to-head vs PyreCast on Aug 15-30 (16 issues at 12Z)
- Why: the PyreCast claim (entries 37-38, 46) rests on 34 fire-days over Aug 12-14; the pooled interval touches 0. The archive has runs for Aug 15-30, and our adj1 runs for those days already exist (entry 52), so no new ELMFIRE runs are needed.
- Pipeline unchanged: `h2h_manifest.py` per issue (same filters: FEDS uncontained + WFIGS-matched at issue, overlapping a complete PyreCast run started 0-18 h before issue, latest run per PyreCast fire), then `h2h_score.py --learned` over all 16 issues pooled. Ours = the existing Aug 15-30 adj1 control runs (`data/perimeter_batch/map2026MMDD-*/runs/physics3/adj1`); a manifest fire with no run of ours is counted as excluded ("no our run"), not dropped silently. Learned order = frozen `data/cell_rank/model.txt` (trained Aug 2-7), as in entry 46.
- Primary: learned order minus PyreCast p50, recall of the top-N cells at equal area (N = observed growth), pooled and per-fire-day mean, paired bootstrap over fire-days. Secondary: adj1 order minus p50; each model's own threshold (IoU, recall, area ratio); buffer.
- Scored once. Any code change needed to run it is committed before scoring.

### 55. 2026-12-17 — Repeatable training (`cell_rank.PARAMS`)
- What: `PARAMS` gets LightGBM `deterministic=True, force_row_wise=True` (the daily models already had them, entry 49). This covers every OOF and refit that goes through `cell_rank.train` (area_learn, worstcase_v2, screen, ensemble_ablation, demo_fit_no_aug2). Same recipe otherwise.
- Why: re-running demo_fit_no_aug2.py gave c 8.559 vs the committed 8.573 (entry 53 addendum), so a frozen rule could not be rebuilt exactly.
- Check: trained on Aug 3-4 (60 fire-days) twice in one process and once each in two processes; predictions on 4.4 M rows bitwise identical (md5 equal).
- Caveat: frozen files made before this date (model.txt, model.json, rule.json, the *_no_aug2 and before_aug14 refits) were trained without these flags; re-running their scripts now gives slightly different numbers than logged (order of 0.001 in IoU, entry 48). They are kept as committed.
- Results (run 2026-12-17; 16 issues Aug 15-30 12Z; one scoring pass, no arms or filters changed):
  - Manifest (summed over the 16 issues): FEDS known at issue 3318; uncontained+matched 1375; PyreCast fires with a complete run in the 0-18 h window 541; matched fire-days 361 (349 distinct PyreCast fires used). Aug 21 had 0 PyreCast runs in window, so 0 fire-days; the other 15 issues had 11-33 each.
  - Scored 228 of 361 fire-days. Excluded 133: no truth at T+12h 63, no our run 56 (fires without an Aug 15-30 batch run; counted, not hidden), no burnable growth 14. All 228 scored fire-days are in the 343-fire-day Aug 15-30 test set of entry 52; the frozen learned model (`model.txt`, trained Aug 2-7) never saw them. The 133 exclusions are not random (no truth = fires with no FEDS perimeter at T+12h; no our run), so the 228 are the fires with both runs and truth.
  - Primary, rank recall at equal area, learned minus PyreCast p50: pooled +0.116 [+0.083, +0.159] (0.384 vs 0.268); per-fire-day mean +0.103 [+0.082, +0.124] (0.323 vs 0.220). Fire-days: learned better 158, worse 51, tie 19. CIs: paired bootstrap over fire-days.
  - Secondary: adj1 minus p50 pooled +0.053 [+0.028, +0.086], mean +0.063 [+0.045, +0.082] (better 146, worse 62, tie 20). Buffer (distance to start) pooled 0.292, mean 0.235: learned minus buffer +0.092 [+0.065, +0.126], adj1 minus buffer +0.029 [+0.009, +0.054], p50 minus buffer -0.024 [-0.044, -0.008] (PyreCast p50 is below the plain buffer). Learned minus adj1 +0.063 [+0.043, +0.084] pooled, mean +0.040 [+0.023, +0.056] (better 138, worse 71, tie 19).
  - Best PyreCast percentile by pooled rank recall: p30 0.278 and p10 0.277 (p50 0.268, p70 0.264, p90 0.260); all below buffer 0.292 and far below learned 0.384 and adj1 0.322.
  - Each model's own threshold (pooled): adj1 recall 0.439, IoU 0.115, area ratio 3.25 (median 4.22); learned (same area as adj1) recall 0.498, IoU 0.133; PyreCast p50 recall 0.203, IoU 0.083, area ratio 1.67 (median 1.45); p90 recall 0.307, IoU 0.068, area ratio 3.81; p10 recall 0.126, IoU 0.073, area ratio 0.84. At its own p50 PyreCast is under-predicting area; adj1 and learned over-predict (3.2x), so threshold recall is not comparable at equal area, and rank recall at equal area is the primary.
  - Caveats: same as entry 38 (PyreCast run_dt is the model start time; the archive first saw runs after issue; one issue per day at 12Z; truth is FEDS, which is coarse and lags); the matched set is conditioned on a PyreCast run existing and on our batch run existing; the 16 issues are not independent (the same fires recur on several days; 349 distinct PyreCast fires but fewer distinct fires overall), so the fire-day CIs are too narrow. Mid-run crashes: first, `h2h_score.py` crashed on Aug 21 (0 manifest fires): fixed by skipping empty issues (commit 797800f). Second, a multi-issue run asserted "learned grid/start differs" on map20260825-74419 only when run after Aug 24 in one process (cross-issue state; passes alone), so Aug 15-24 came from the multi-issue run and Aug 25-30 from one process each; pooled by the new `scripts/h2h_pool.py` from the per-day `results_learned_*.json` rows through the same `report()`. Per-fire scores are unaffected (the assert is a guard).
- 2026-12-17 check on the split scoring: Aug 24 (the last day of the multi-issue run) re-scored alone in a fresh process gives identical per-fire rows (32 fire-days), so the earlier days were not affected by the cross-issue state that tripped the assertion on Aug 25. Cause of that assertion still unknown.

### 56. 2026-12-26 — Forecast batches run a few focus fires only (`scripts/multiday.py manifest`, `FOCUS`, default 5)
- What: a new manifest keeps, per issue, the 5 eligible fires (uncontained, WFIGS-matched, as before) with the fastest FEDS area growth over the last ~24 h (latest perimeter minus the latest one >= 18 h older; known at issue). `FOCUS=n` changes the number, `FOCUS=0` keeps every fire. The model, its settings and the 11 members are unchanged; existing manifests and runs are untouched.
- Why: cost. On the Aug 2-30 fire-days with features (29 issues, 714 fire-days) the top 5 by recent growth are 20% of the runs and hold 60% of the observed growth area and 67% of the biggest 10% of fire-days. Top 3: 12% / 47% / 50%; top 10: 39% / 80% / 90%. Ranking by fire size is worse (top 5: 36% / 42%).
- Check: Aug 20 goes from 77 tasks to 5; `FOCUS=0` gives the same 77 tasks as the frozen Aug 15-30 list.
- Caveats: the number 5 and the ranking were chosen on days already used for development. Focus fires are fast growers, so scores on them are not comparable with entries 33-54 and do not measure skill on ordinary fires; a fresh skill test needs `FOCUS=0` or a random sample. Daily retraining also gets fewer and faster-growing training fires. 4 in 10 km2 of growth, and a third of the biggest days, fall outside the focus fires.

### 57. 2026-12-26 — Base-model screening on existing runs: heat and growth history help location; area inputs, terrain, wind do not (`scripts/screen2.py`, `data/screen2/{anatomy,cv,area_pall}.md`)
- Development, not a test: Aug 2-30 (714 fire-days, 95 fires, all used as test days before), out of fold by fire, no new ELMFIRE runs, nothing frozen or adopted. Features use only detections, perimeters and the HRRR run known at the issue.
- Anatomy: 94% of observed growth lies inside the ranked domain; a quarter of the training fires costs -0.008, half -0.005 (more fires still help a little); 100 rounds instead of 300 +0.003, 1000 rounds -0.004.
- Location, mean IoU at the observed area (base 0.221): +hot (detection recency, FRP density) +0.016 [+0.012, +0.020]; +grow (earlier growth, local advance) +0.008 [+0.004, +0.012]; +hot+grow 0.240, +0.020 [+0.015, +0.025], 403 better / 246 worse; heat along the edge +0.011; wind +0.001 and terrain -0.001 (null); everything 0.236. Smoothing the score: null or worse. At the persistence area: +hot+grow +0.008 [+0.005, +0.011].
- Growth area: adding activity and mean-weather scalars to the ridge changes nothing (0.193 vs 0.192, +0.000 [-0.001, +0.001]); small tree models are no better. Known area: 0.236.
- Reading: candidate to freeze = base + hot + grow. Caveats: best of 9 feature sets on used days, so the gain is optimistic; CIs resample fire-days, not days or fires; needs one test on unseen days.

### 58. 2026-12-26 — Forecast weather for growth area and worst case: no gain; basic predictions as yardstick (`scripts/weather_area.py`, `data/screen2/weather_area_*.md`, `baseline_*.md`)
- Weather per fire-day from the HRRR run issued at the issue (12 h), plus the previous day's 12Z run for change since yesterday. Timing: peak, top-3 h and late wind, wind shift, VPD, RH, dry hours, hot-dry-windy. Upper: gust, rain, mixing height, CAPE, continuous Haines, ventilation. Same 714 fire-days (development); area models held out by day AND fire (cell scores by fire only, same for every arm); CIs resample days. Comparison fixed before results.
- Area (cell order "pall"), mean IoU: now 0.191; +timing +0.000 [-0.002, +0.002]; +upper -0.000 [-0.002, +0.001]; +both -0.001 [-0.003, +0.002]; trees no better; known area 0.236. The log error of the learned part gets worse with weather in the ridge (1.453 -> 1.532). Same with the base order.
- Worst case at equal total area (10x observed growth): current rule captures 0.860 pooled and 0.844 on the biggest 10% of fire-days, 78% of fire-days at >= 80%. A 90% quantile tree model: 0.841 / 0.797 / 86%; with all weather 0.835 / 0.781 / 90%. So the quantile model covers more ordinary days and misses more of the big ones; no CIs were computed.
- Location against basic predictions, equal (observed) area, mean IoU: wind ellipse 0.138, even ring 0.164, ELMFIRE order 0.181, learned (base) 0.221. Learned - ellipse +0.083 [+0.074, +0.093], better on 512 / worse on 150; learned - ring +0.057 [+0.049, +0.065], 469 / 193. The ellipse uses each fire's mean HRRR wind and FBP length-to-breadth, no fuel or terrain; it is not a tuned operational model.
- Reading: weather is not adopted as an area or worst-case input. ELMFIRE still uses HRRR weather for its spread. Likely reasons, not tested: 29 days of one month hold few distinct weather situations; FEDS outlines are coarse (~375 m, 12-hourly); suppression is not modelled.

### 59. 2026-12-26 — Plan for a one-time September test of "base + hot + grow", frozen before any September data was read (`scripts/sept_test.py`, `data/sept_test/rule.json`)
- Frozen: two cell-ranking models trained on identical rows, the 714 Aug 2-30 fire-days with extra features, with the screen2 recipe (same sampling seeds, parameters, 300 rounds): `base` = the 13 cell_rank features, `new` = base + the hot and grow groups of entry 57. Model files, column names and sha256 in `data/sept_test/rule.json` (with the UTC freeze time); reloaded models predict identically. No model was changed for this test.
- Population: 12Z issues Sep 3-29 2026; FEDS fires known at issue, matched to WFIGS and uncontained at issue (same rule as before, FOCUS=0), and with a FEDS perimeter recent enough that the case can start (at or before the issue, no older than 00Z three days before it; uses nothing after the issue). On Aug 15-30 this condition keeps all 517 completed and all 260 "no hot cells" tasks and drops all 598 "no FEDS start" tasks.
- Sample: simple random sample of 240 tasks over all eligible fire-days pooled, numpy default_rng(0), drawn once (all if fewer); the list is committed before any run. Late August gave 343 scorable of 777 such tasks (44%), so about 100 scorable fire-days are expected. No top-up and no stopping rule, whatever the count turns out to be. One retry of runs that fail for reasons other than the two data exclusions.
- Primary: mean IoU at the observed growth area, new minus base, paired, 95% interval from resampling fires (all days of a fire together), 10000 resamples, seed 0.
- Secondary: the same difference at the persistence area (alpha 3), intervals resampling days; the subset of fires whose FEDS id is not in the Aug 2-30 training set; mean IoU of ELMFIRE order, even ring and wind ellipse on the same fire-days at the observed area, and new minus each.
- Decision rule: candidate for adoption only if the primary interval is above 0 and the persistence-area difference is not negative (mean >= 0). Otherwise keep the current model. Report either way.
- Caveats: the feature set was picked as best of 9 on used days, so a smaller gain than +0.020 is expected; with about 100 fire-days the interval will be about +-0.013 or wider; large-fire FEDS archive only, as in late August; WFIGS containment dates are as recorded now. For the Sep 3 issue the case's perimeter history includes Aug 31 (as an August issue would see three days back), but the fire list starts at Sep 1 snapshots.
- Pipeline changes for September (August behaviour unchanged): `multiday.py` takes the snapshot month from FEDS_SNAP and earlier history from FEDS_PREV; `fire_observations.py` accepts several snapshot folders. Regression: the FOCUS=0 manifest of Aug 20 still gives the same 77 tasks as `tasks_1530.txt`.

### 60. 2026-12-27 — September test result: base + hot + grow not adopted (`data/sept_test/results.md`, plan in entry 59, scored once)
- Sampled 240 of 391 eligible fire-days (Sep 3-29); 103 runs completed, 137 excluded for no associated VIIRS heat in the 6 h before issue; of the 103, 39 had no FEDS perimeter at exactly +12 h (or none before issue) and 15 no observed burnable growth. Scorable: 49 fire-days, 17 fires, 23 issue days, half of the ~100 planned.
- Primary, mean IoU at the observed area: base 0.201, new 0.213, +0.012 [-0.009, +0.032] (fires resampled), 23 better / 15 worse / 11 tied. The interval includes 0: fails the rule. Persistence area: 0.133 -> 0.129, -0.004 [-0.011, +0.002], negative: fails the second condition as well. Decision by the frozen rule: keep the current model.
- Secondary: 14 fire-days of 7 fires not in training +0.020 [+0.002, +0.029] (fires resampled), [-0.001, +0.038] (days resampled); too small to lean on. New minus ELMFIRE order (0.165) +0.048 [+0.025, +0.074], ring (0.157) +0.056 [+0.026, +0.092], wind ellipse (0.108) +0.106 [+0.063, +0.153] (days resampled). The current model (base, retrained on Aug 2-30) also has a higher mean than all three (0.201); its intervals against them were not in the plan and were not computed.
- Exclusion check (after scoring): 127 of the 137 no-heat fire-days have no VIIRS frame near the fire in the 6 h window, and 117 have a last FEDS outline 24 h old or more, the same pattern as Aug 15-30 (230 of 260; 222 of 260). They look like quiet fires; no sign of a download fault. The share is higher than in late August (57% vs 33% of startable tasks), which is why the yield was half the plan.
- Reading: inconclusive on size, not evidence of no effect. The estimate (+0.012) is in the direction of the August one (+0.020) but smaller, and the test was underpowered. No top-up from the remaining 151 eligible September fire-days (entry 59 rule). A further test needs new days, a new frozen plan and a sample sized on scorable fire-days (about 20% yield in September).

### 61. 2026-12-27 — Past years for the growth-area model: data exist for 2018-2021, but more rows alone do not help (diagnostic, no model changed)
- Availability (queried 2026-12-27): FEDS large-fire outlines, twice daily, exist for 2018-2021 (VEDA `eis_fire_lf_perimeter_archive`, queried May-Nov). None found for 2022-2024 (August queried). The 2025 NRT collection (Mar-Nov queried) holds only RussiaEast. HRRR 12Z hourly and sub-hourly files answer for Aug 15 of every year 2016-2025; VIIRS fire granules (VNP14IMG, VJ114IMG) for Aug 15 of 2018-2021. WFIGS has >= 1000 acre incidents for 2016-2025, 76-92% per year (73% in 2025) with a containment, control or out date.
- 12Z fire-days with an outline at +12 h, growth > 0.01 km2 and an outline 18-72 h earlier, May-Nov: 2018 2897, 2019 1791, 2020 2154, 2021 2843 = 9685 from 1243 fires. Matched to WFIGS on 8 dates per year (570 such fire-days): uncontained 398 (70%; 2018 61%, 2019 37%, 2020 83%, 2021 85%), no incident 166, contained 4, no end date 2. That suggests roughly 6600 uncontained fire-days, against 714 (95 fires) now.
- Does it help? Target log growth km2 at +12 h, given growth; features only log size, three recent growth rates, age and day of year from FEDS areas (no weather, heat or ELMFIRE; containment not filtered). Test Aug 2026, 666 fire-days of 111 fires, folds by fire. Log-RMSE: constant 1.935; ridge on Aug 2026 1.308; ridge on 2018-21 alone 1.335; ridge on both 1.331; trees on Aug 2026 1.389, on 2018-21 alone 1.309, on both 1.304 (vs ridge Aug 2026 [-0.034, +0.025], fires resampled).
- Reading: a model that never saw 2026 is about as good as one trained on it, so the past years are compatible; but with growth-history features the error stays near 1.3 however many rows are added. Corrects the suggestion made after entry 60 that more fires would be the lever by itself. What past years could still add is weather variety (four seasons instead of 29 days, entry 58), not tested here.
- Caveats: development days; reported FEDS area, not the burnable-cell target of entry 47, so numbers are not comparable with its log-RMSE; ad hoc scripts, not kept in the repo.

### 62. 2026-12-27 — Observed weather and 12 h growth over five seasons: a real but very small gain, not pursued (`scripts/past_weather.py`, `data/past_weather/results.md`)
- What / why: entry 58 found no gain from forecast weather on 29 days. Here gridMET weather of the same day (observed, so close to a perfect daily forecast) on 6904 uncontained WFIGS-matched 12Z fire-days, 818 fires, 707 days (May-Nov 2018-2021, May-Aug 2026). Target: log growth km2 at +12 h given growth. History = size, three recent growth rates, age, day of year. Weather = wind, VPD, ERC, FM100, rain, wind x VPD, changes since yesterday, wind turn. Leave one year out. Comparison, primary and control fixed before results; run once.
- Primary (trees, log-RMSE): 1.344 -> 1.321, -0.023 [-0.033, -0.014] (days resampled; the same with fires). Control with days shuffled: -0.001 [-0.008, +0.005]. Ridge: -0.014 [-0.023, -0.006]. All five held-out years improve, the interval excludes 0 in 2018 and 2020 only; 2026 -0.020 [-0.048, +0.005]. Biggest 10% of growth: 1.638 -> 1.594.
- Size: about 3% of the remaining squared error. Scaled along entry 57 (log-RMSE 1.53 = mean IoU 0.192, 0 = 0.236) that is roughly +0.001 IoU: an extrapolation, not a measurement.
- Reading: weather does carry signal, so entry 58's null was partly lack of days, but even observed daily weather leaves nearly all of the error. Not adopted; the HRRR archive for 2018-2021 is not fetched. Growth area looks close to what these inputs allow.
- Caveats: daily means at one 4 km cell, so gusts, fronts and hourly timing are not tested; conditional on growth > 0.01 km2, so whether a quiet fire wakes up is not tested; reported FEDS area, whose 375 m / 12 h coarseness and missed detections put an unknown floor under the error; development data. WFIGS match uses the outline's bounding box.

### 63. 2026-12-30 — Plan: accuracy of the current model on 2018-2021 fires, fixed before any run (`scripts/past_test.py`, `data/past_test/plan.json`)
- What / why: every score so far is from August-September 2026. This measures the frozen model (cell order `data/sept_test/model_base.txt`, geo area rule, tight worst case; all trained on August 2026, sha256 in plan.json) on four seasons it never saw. Nothing is tuned or adopted from it.
- Sample: 40 random fire-days per year (seed 0, drawn once, no top-up) from the uncontained, WFIGS-matched 12Z fire-days of entry 62, from 2018-07-13 (first 12Z HRRR run with 24 h): 160 fire-days, 120 fires, 134 days. The population already requires growth > 0.01 km2 at +12 h, because the overlap score is undefined without growth; so this says nothing about quiet fires or false alarms.
- Primary: mean IoU at the observed growth area, our cell order minus ELMFIRE's, fires resampled. Secondary: ring and wind ellipse; the whole forecast at its own area vs ELMFIRE as it is; growth inside the tight worst case; each year.
- Inputs as in entry 59 (archived HRRR 12Z forecast, previous-day gridMET fm100, 11 members) except fuels: LANDFIRE LF2016 instead of LF2025 (`LANDFIRE_YEAR`), because LF2025 maps already contain the scars of these fires, which would leak the answer. Cost: burns between 2017 and the fire are missing.
- Other differences from 2026: S-NPP and NOAA-20 only (no NOAA-21), FEDS archive outlines, older HRRR versions (v3 until December 2020).

### 64. 2026-12-30 — Result: the current model holds up on 2018-2021 fires (`data/past_test/results.md`, plan in entry 63, scored once, out of sample)
- 139 of 160 sampled fire-days scored (104 fires). Not scored: 18 without satellite heat in the 6 h before the issue (by design), 1 HRRR file missing (404), 1 network failure not retried because the free-disk stop came first, 1 without burnable growth in the domain. No top-up.
- Primary, mean IoU at the observed growth area: ours 0.227, ELMFIRE 0.182, +0.045 [+0.029, +0.061] (fires resampled; better 96, worse 38). Ring 0.172 (+0.055 [+0.035, +0.074]), ellipse 0.131 (+0.096 [+0.074, +0.117]).
- Whole forecast at its own area: 0.177 vs ELMFIRE as it is 0.131, +0.046 [+0.028, +0.063]; median forecast / observed area 1.19 vs 4.06.
- Tight worst case: 90.4% of all growth inside, 85.7% per fire-day on average, but only 79.1% of fire-days have at least 80% inside.
- By year ours - ELMFIRE: 2018 +0.030, 2019 +0.055, 2020 +0.065, 2021 +0.033; every interval above 0. Worst case weakest in 2019 (79.5% of growth).
- By growth size (thirds, looked at after scoring, so descriptive): ours 0.177 / 0.223 / 0.280, ELMFIRE 0.160 / 0.193 / 0.192. Most of the advantage is on larger growth. The worst case still missed 57% of the growth of one of the five largest days (map20210820-2021011421, 40 km2).
- Reading: August 2026 training carries over to other seasons, with one satellite fewer and 2016 fuels. Not comparable one to one with 0.221 (August, cross-validated) or 0.201 (September): the fires, inputs and outline archive differ.
- Caveats: only fire-days with growth, so false alarms on quiet fires are not measured; and those in entry 63.

### 65. 2027-01-01 — Plan: false alarms on 2018-2021 fire-days that did not grow, fixed before any run (`scripts/quiet_test.py`, `data/quiet_test/plan.json`)
- What / why: entry 64 covers growing fire-days only, so it cannot say how often the model forecasts growth that never comes. Same frozen models (sha256 in plan.json), same four seasons; nothing is tuned or adopted.
- Population: the 12Z fire-days of entry 63 with growth <= 0.01 km2 at +12 h instead of more: 13,264, against 5,804 growing ones, so about 70% of uncontained fire-days are quiet.
- Sample: per year 20 whose outline grew at the issue overpass itself ("fresh") and 60 whose outline did not ("still"); 320 fire-days, 247 fires, seed 1, drawn once, no top-up. Averages are weighted back to the population.
- No VIIRS heat within 3 km in the 6 h before the issue means no forecast, hence no false alarm, for ours and ELMFIRE alike. This is checked first and only fires with heat are simulated. The rule moved unchanged into `multiday.associate`, so the screen and the forecast share it.
- Primary: among quiet fire-days with a forecast, the share with at least 1 km2 of forecast growth, ours minus ELMFIRE as it is, fires resampled. Secondary: 0.5 and 5 km2, false area, AUC of forecast area for growing (entry 64) vs quiet against ELMFIRE and the recent growth rate, share of alarms on fires that grew, worst-case area.
- Features are computed in the operational mode that never reads the +12 h outline (checked equal to the cached ones on an August fire). Inputs otherwise as entry 63.
- Expectation noted in advance: the models were trained on growing fire-days only, so they have no way to forecast "nothing" (minimum one cell) and may overpredict here.

### 66. 2027-01-01 — Result: few false alarms on quiet 2018-2021 fires, but the skill is the recent growth rate (`data/quiet_test/results.md`, plan in entry 65, scored once, out of sample)
- 318 of 320 fire-days resolved (2 HRRR files missing, 404). 202 had no fresh VIIRS heat, so no forecast (every one had at least one overpass 06-12Z); 116 were simulated (101 fires). Weighted, 25.9% [20.6, 31.4] of quiet fire-days get a forecast at all.
- Primary, quiet fire-days with a forecast, share with >= 1 km2 of forecast growth: ours 22.1% [14.9, 30.9], ELMFIRE 77.0% [66.3, 87.3], difference -54.9 points [-66.1, -43.4]. At 5 km2: 3.1% vs 35.4%.
- Mean false area 0.95 km2 vs 13.60; median 0.03 vs 2.75. Tight worst case: mean 8.36, median 0.22.
- Growing (entry 64) vs quiet by forecast area, AUC: ours 0.824 [0.766, 0.875], ELMFIRE 0.658. The fire's recent growth rate x 12 h alone gives 0.824; ours minus that 0.000 [-0.013, +0.012].
- In the natural mix, 82.6% [75.8, 88.3] of our >= 1 km2 alarms are on fires that grew (ELMFIRE 63.9%; base rate 59.9%), while 70.3% of growing fire-days are alarmed (ELMFIRE 91.5%).
- Weak spot: quiet days whose outline had just grown at the issue overpass: 40 of 64 alarmed, against 6 of 52 of the others (unweighted).
- Reading: the expectation in entry 65 (overprediction on quiet fires) was wrong on average, because the geo area rule follows the recent growth rate. The same rule means the model adds nothing beyond that rate on whether a fire will grow, and it will miss fires that wake up. Its own contribution is where the growth goes (entry 64).
- Caveats: those in entry 65; growing and quiet fire-days were drawn and simulated in separate runs of the same pipeline.

### 67. 2027-01-01 — Plan: a model for whether a fire grows at all in 12 h (`scripts/stop_wake.py`), fixed before any model was trained
- What / why: entry 66 found that our forecast area separates growing from quiet fires no better than the recent growth rate. This trains on both kinds. Two cases: "stop" (fresh FEDS heat at the issue) and "wake-up" (none, but heat within 5 days; FEDS closes a fire after that).
- Rows: every uncontained, WFIGS-matched 12Z FEDS fire-day May-Nov with outlines 18-72 h before and +12 h after: 13,015 in 2018-2021, 3,652 in 2026. Target: growth > 0.01 km2. FEDS heat agrees with the VIIRS screen of entry 65 on 258 of 320 quiet fire-days.
- Data trap: in the 2026 NRT feed `t` repeats the last heat time for quiet fires and the real time is only in `primarykey`. Entry 62 used `t`; its rows are growing fire-days, which are not affected.
- Inputs: growth history; then FEDS heat (new detections, FRP, active line length, time since heat); then gridMET weather of the day before (known at issue); then of the day itself (observed, so an upper bound for forecast weather, never frozen).
- Development: 2018-2021, leave one year out, trees with fixed settings, no tuning. Primary: AUC on "stop" against the recent growth rate alone, fires resampled.
- Freeze: history + heat; the day-before weather joins only if its development gain is at least +0.005 AUC with an interval above 0 on "stop". Then one test on 2026. Use it only if the 2026 "stop" gain over the recent rate has an interval above 0. "Wake-up" is secondary.
- Caveat: the 2026 outlines were used for the growth-area and cell models (August) and entry 62, but never for this question.

### 68. 2027-01-01 — Result: whether a fire grows is predictable beyond its recent growth rate (`data/stop_wake/{dev,test}.md`, plan in entry 67)
- Test, frozen on 2018-2021, scored once on 2026 (out of sample). "Stop" (fresh heat, 1,482 fire-days, 215 fires, 72% grew): AUC 0.814 [0.784, 0.841] vs recent growth rate 0.714, +0.100 [+0.073, +0.130]. Passes the rule of entry 67. Flagging 90% of growing fire-days also flags 51% of quiet ones (recent rate 63%).
- "Wake-up" (no fresh heat, heat within 5 days, 2,170 fire-days, 15% grew): 0.791 vs 0.762, +0.029 [+0.001, +0.054]; just above 0.
- Chances are close to what happened on 2026 (e.g. forecast 0.96 / grew 0.94, 0.38 / 0.30, 0.04 / 0.04), slightly high in the middle.
- Development (2018-2021, leave one year out): "stop" 0.823 vs 0.759, +0.064 [+0.052, +0.079], every year better. FEDS heat gives +0.042 over growth history. Weather of the day before +0.001 (left out by the rule). Observed weather of the day itself +0.027 [+0.021, +0.035] more: an upper bound for forecast weather.
- On 232 of the 255 fire-days simulated for entries 64 and 66 (development, matched ones only): 0.799 vs 0.748 for our forecast area, +0.051 [+0.005, +0.100]. Most unmatched ones should be fires without FEDS heat for 5 days (not checked), so 0.748 is not comparable with the 0.824 of entry 66.
- Status: accepted as a growth chance, not yet connected to the forecast, map or area rule. Whether it improves the forecast area or its overlap is not tested.
- Caveats: growth is FEDS growth > 0.01 km2, so cloud and smoke hide some; the next outline is the same afternoon, so this is morning-to-afternoon growth; gridMET is a daily mean.
