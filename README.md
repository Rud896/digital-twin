# TwinAPU — digital twin of a reciprocating air compressor

A working prototype built on **real industrial data**: the air-production unit (APU)
of a metro train, published as the **MetroPT-3** dataset (UCI ML Repository id 791,
also mirrored on Kaggle, CC BY 4.0). 1.52 M sensor samples at 10 s resolution from
February to September 2020, including four operator-reported air-leak failures.

The twin does four things:

1. **Simulates sensor data** from first principles (receiver mass balance, load/unload
   controller, oil thermal ODE, leak orifice model).
2. **Schedules maintenance** from a health index and its degradation trend.
3. **Prices the machine** — energy and maintenance cost for any operating conditions.
4. **Reconciles ideal and real behaviour** with a physics + ML hybrid model.

```
streamlit_app.py             the Streamlit dashboard (deployed on Render)
backend/physics.py           first-principles reciprocating compressor model
backend/cost.py              energy / maintenance cost model
backend/maintenance.py       health -> intervention date, RUL, work-order content
backend/simulate.py          load/unload duty-cycle simulator, scenario compare
backend/app.py               FastAPI service behind the browser dashboard
backend/train.py             trains twin.joblib against the measured windows
backend/transfer.py          reuse study against the second compressor (MetroPT-2)
backend/data_prep.py         raw MetroPT log -> five-minute window tables
backend/export_static.py     inlines the dashboard into one self-contained page
frontend/                    browser dashboard (index.html, app.js, engine.js, CSS)
frontend/vendor/             Chart.js, vendored so charts work offline
data/health_timeseries.csv   50,782 five-minute windows the dashboard reads
data/windows_5min.csv        the full window table, 50,782 x 26 columns
data/metropt2_windows.csv    the second machine's windows, for the transfer study
data/failures.csv            the four operator-reported air-leak events
data/provenance.json         where every row came from
models/twin.joblib           the trained hybrid model (3.0 MB)
models/transfer_source.joblib  model trained on MetroPT-3 for the transfer study
models/metrics.json          calibration, hybrid accuracy, health components, provenance
models/transfer.json         reuse study against the second compressor
site/index.html              the exported dashboard the static host publishes
TwinAPU-portable.html        the same page, for opening offline from disk
TwinAPU-technical-explanation.pdf  the technical note
scripts/                     data fetch, training, sweeps, figures, deck, report builds
artifacts/                   sweep results, report figures, deck renders
Minor-Project-Report.pdf     the submitted report, served by the download tab
Minor-Project-Report.docx    editable version of the same report
GROUP_5_revised.pptx         the review deck, 28 slides
GROUP_5_concise.pptx         the same deck cut to 21 slides for a 15–20 minute review
requirements.txt             the four pinned packages (see Deployment)
requirements-dev.txt         extra packages to rebuild figures, deck and PDF
.python-version              Python 3.12.11, so the host builds the pinned stack
.gitignore                   keeps the virtualenv and the raw logs out of git
```

The only input not in the repository is the raw MetroPT log (~209 MB): `scripts/fetch_data.sh`
restores it into `rawdata/` when a table has to be rebuilt. Every table, model, figure and
report file above is committed, so a clone reproduces the published numbers as it stands.

## Run it

> **Needs the raw log.** These steps run from a clone once `scripts/fetch_data.sh` has pulled
> the MetroPT archive into `rawdata/`. The page they serve is the browser dashboard in
> `frontend/`, which is what <https://twinapu-dashboard.onrender.com> publishes; the Streamlit
> view is described in [Deployment](#deployment).

```bash
bash scripts/fetch_data.sh          # ~209 MB from UCI
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt  # only for the sweep figures (matplotlib)

cd backend
python data_prep.py                 # ~1 min, builds data/windows_5min.csv
python train.py                     # calibrates + trains + scores health
python -m uvicorn app:app --host 0.0.0.0 --port 3001
```

Open <http://localhost:3001>. If `data/` and `models/` are already present you can skip
the build steps and start the server directly.

> **Do not open `frontend/index.html` from your file manager.** The dashboard holds no
> data of its own — every panel is filled by the API — so loading it over `file://`
> gives an empty page (it now stops with a card that says so). Always load it through
> the running server.

## Technical write-up (PDF)

A 13-page explanation of the model — equations, dataset and sensor provenance, compressor
specification, hybrid training, health index, validation, terminology and limitations:

```bash
python scripts/make_pdf.py     # needs reportlab; fonts are in assets/fonts
```

Regenerate the tuning study and its figures:

```bash
python scripts/sweep.py        # ~90 model fits, a few minutes
python scripts/plot_sweeps.py  # redraws the PNGs from the saved results
```

The transfer study needs the 1.2 GB MetroPT-2 log (Zenodo record 7766691), which is not
vendored here:

```bash
curl -L -o /tmp/metropt2.csv https://zenodo.org/api/records/7766691/files/MetroPT2.csv/content
python backend/transfer.py     # writes data/metropt2_windows.csv + models/transfer.json
```

Output: `TwinAPU-technical-explanation.pdf`, with a table of contents and PDF bookmarks.

## Portable single file — any device, no install

> `backend/export_static.py` is tracked, and so are the two files it writes. Running it
> regenerates `TwinAPU-portable.html` and `site/index.html`, so the static deployment picks up
> any change to `frontend/` on the next push — see [Deployment](#deployment).

`backend/export_static.py` inlines the dashboard, Chart.js, the trained data and a
JavaScript port of the physics / cost / simulator models into one file:
**`TwinAPU-portable.html`** (~2 MB, of which 1.7 MB is data: the 30-day replay buffer accounts
for most of the growth).

```bash
cd backend && python export_static.py
```

Open that file in any browser — desktop, tablet or phone, online or offline. It needs
no Python, no server and makes no network requests at all; the cost form and the
simulator compute in the browser with the same equations as the Python service
(checked to match it to the cent). Use it to demo the twin where you cannot install
anything, or drop it on any static host.

## The physics model (`backend/physics.py`)

For a single-stage reciprocating machine:

* isentropic specific work `w_s = k/(k-1)·R·T₁·(r^{(k-1)/k} − 1)`
* indicated work `w_i = w_s / η_ind` (valve throttling + clearance losses)
* volumetric efficiency `η_v = 1 − C·(r^{1/n} − 1)`
* mass flow `ṁ = η_v · V_d · N · ρ₁`
* shaft → electrical `P = ṁ·w_i /(η_mech·η_motor·η_drive)`, current `I = P/(√3·V·PF)`
* discharge temperature `T₂ = T₁·r^{(n-1)/n}`
* three-state blend: loaded / idling / stopped (a stopped machine draws no idle power)
* lumped-capacitance oil model `C·dT/dt = Q_gen − UA·(T − T_amb)`
* leak orifice `ṁ_leak = C_d·A·√(k·p·ρ)`

Geometry and efficiencies are nameplate values. Only two lumped constants are
identified, on the **normal first month only**: one electrical gain and the oil
heat-balance constants.

## The hybrid model (`backend/train.py`)

`ŷ = physics(x) + residual_ML(x)` — a gradient-boosted tree learns what the
equations miss (duty cycle, pressure decay, cycle rate, oil temperature, machine age).

Test period: March–September 2020 (every reported failure is in the test set).

| Target | Physics only | ML only | **Physics + ML** | R² | Hybrid gain |
|---|---|---|---|---|---|
| Motor current (A) | 0.260 MAE | 0.326 MAE | **0.054 MAE** | 0.986 | −79 % vs physics, −83 % vs ML |
| Oil temperature (°C) | 26.5 MAE | 9.8 MAE | **4.12 MAE** | 0.18 | −84 % vs physics, −58 % vs ML |

The current model is the strong result: the ideal gas model gets the shape right, the
ML layer removes the systematic offset. The oil loop needs more than a model — the test
period sits **7.4 °C warmer** than the training month, and no February-only fit can know
that. Two things fixed most of it: a properly tuned residual model (5.37 → 5.31 °C) and,
more importantly, the online offset correction a commissioned twin carries (→ 4.47 °C, then
R² turning positive for the first time).

The dashboard plots both error curves and the month-by-month error on the **Model card**
tab, so the claims above can be checked against the fit rather than taken on trust.

## Health index and maintenance

Four indicators, each scaled against the normal month and combined as
`health = 100·exp(−0.45·Σ wᵢzᵢ)`:

| Indicator | Weight | Physics behind it |
|---|---|---|
| Leakage | 0.35 | receiver pressure decay while unloaded |
| Duty cycle | 0.35 | loaded fraction over 24 h — a leak forces more running |
| Thermal | 0.18 | sump temperature above baseline |
| Electrical | 0.12 | hybrid residual on motor current |

Validation on the four reported leaks: 95 % of failure-window samples fall below the
service threshold (60), the healthy month averages 94 with 0 % false alarms, and the
index drops to 18–19 during each reported event (flagged days ahead of the report).

The planner projects the health trend forward and returns a date, a risk band, days to
the service limit, an RUL estimate, and the maintenance actions per subsystem — capped
by the OEM interval.

## Cost model

`POST /api/cost` takes tariff, running hours, discharge pressure, inlet temperature,
demand, capacity, leakage and degradation, then reports cost per hour / day / month /
year, per 1 000 m³, energy, CO₂, the leakage share and sensitivities (1 bar of pressure,
10 °C cooler intake, leak repaired).

## Live replay on logged data

The **Replay** tab answers a different question from the simulator: not "what would the twin
say under this scenario" but "what did the twin say at the time, window by window".
`GET /api/replay` returns the logged windows between any two timestamps, and the tab plays
them in order:

* **range** — a start and end datetime, or the 24 h / 7 d / 30 d / whole-record presets
* **rate** — 1 to 120 windows per second, adjustable while it runs, plus play / pause and
  back-to-start
* **live trace** — measured motor current against the twin's prediction for the same window,
  with reservoir pressure and oil temperature on a second axis, redrawn as each window lands
* **readouts** — cursor timestamp, measured and twin current, oil, discharge, reservoir and
  health index, all for the window under the cursor

Nothing is recomputed during playback: the twin prediction is stored alongside every logged
window by `backend/train.py`, so the replay compares the model against what the machine
actually drew at that moment.

Above the controls sits a process drawing of the **air production unit that produced the
data** (Metro do Porto APU), in the usual textbook notation: the intake filter and its drain,
a bow-tie intake valve with its solenoid, the single-stage reciprocating compressor drawn as a
cylinder with piston, rod and crank on a 400 V three-phase motor, the cyclonic oil separator
with the H1 discharge valve, the twin desiccant towers with their changeover and purge
valves, a coalescing filter, the pneumatic panel with pressure gauge and flowmeter, the
reservoir on its saddles, and the train air consumers. The parts are joined by the pipework
in the order the air actually travels, with flow arrows, instead of standing as separate
boxes. The instrument tags sit on the points they measure — TP2 on the discharge, DV at the
dryer outlet, TP3 in the panel, oil temperature on the crankcase, motor current at the drive,
reservoir pressure in the tank — so the picture and the numbers describe the same machine.
The compressor's state pill changes (loaded / unloaded / stopped), its piston moves while it
runs, and the reservoir fills, all following the replay cursor.

## API

> These routes are served by `backend/app.py` (FastAPI) from a clone. The static deployment
> has no server: `backend/export_static.py` bundles one response per route and `static-api.js`
> answers the same paths in the browser, with `/api/cost` and `/api/simulate` computed by
> `engine.js`. See [Deployment](#deployment).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/overview` | live state, KPIs, health, next maintenance |
| GET | `/api/timeseries?hours=168` | measured vs twin, health, pressure |
| GET | `/api/replay?start=…&end=…` | logged windows for the replay panel, any range |
| GET | `/api/maintenance` | full schedule + component actions + back-test |
| POST | `/api/cost` | cost model |
| POST | `/api/simulate` | generate a scenario with the physics twin |
| GET | `/api/model` | metrics, calibration constants, error curves, provenance |
| GET | `/api/export.xlsx` | the predicted output as a workbook (see below) |
| GET | `/api/transfer` | from-scratch vs transfer results on MetroPT-2 |

## Downloading the predicted output

The **Download Excel** button (top bar and Model card tab) calls `/api/export.xlsx` and
returns one workbook with three sheets:

| Sheet | Contents |
|---|---|
| Predictions | all 50,782 windows: measured current, physics estimate, twin output, residual, measured/physics/twin oil temperature, discharge, receiver, load fraction, leak decay, health index and its four components, reported-fault flag |
| Daily summary | 214 days of energy, cost, mean current, twin error, duty, leak and health |
| Model performance | the accuracy tables, train/test windows, dataset provenance and the held-out error by month |

`?days=N` limits the export (e.g. `/api/export.xlsx?days=30`). The file is written
row-by-row with xlsxwriter in streaming mode: 50 k rows takes about 15 s and stays
under 10 MB.

## What drives the predictions

Two numbers per input, both computed on the held-out period (`metrics.json → factors`):

- **effect** — mean shift in the predicted value when the input moves by one inter-quartile
  range, i.e. how far the twin travels for a realistic change
- **if shuffled** — the increase in MAE when that input is randomly shuffled, i.e. how much of
  the accuracy genuinely depends on it

**Motor current** (shipped model, 17 inputs). Almost all of the signal is in how hard the
machine is working and how loudly it is doing so:

| Factor | Effect on output | MAE if shuffled |
|---|---|---|
| Current ripple (`i_std`) | 0.097 A | +0.040 A |
| Load fraction | 0.023 A | +0.013 A |
| Pressure switch H1 | 0.011 A | +0.004 A |
| Receiver minimum | 0.008 A | +0.004 A |
| Receiver pressure | 0.010 A | +0.003 A |
| Oil temperature | 0.002 A | +0.002 A |
| Everything else (11 inputs) | <0.002 A each | <0.001 A each |

The physics term carries the pressure and speed dependence; the residual model spends its
capacity on ripple and duty. Shuffling discharge pressure outright costs less than 0.001 A,
which is the point of putting physics first: the thermodynamic response is not learned, so
it cannot be forgotten.

**Oil temperature** (15 inputs). Duty and use, not thermodynamics, dominate the residual:

| Factor | Effect on output | MAE if shuffled |
|---|---|---|
| Load fraction | 0.19 °C | +0.045 °C |
| Leak decay rate | 0.65 °C | +0.028 °C |
| Air pulse rate | 0.05 °C | +0.030 °C |
| Start rate | 0.16 °C | +0.021 °C |
| Discharge pressure | 0.16 °C | +0.013 °C |

The leak-decay effect is large per unit because that channel moves a lot during faults;
it is the clearest example of a sensor the physics model cannot see but the residual can.

## How tuning moves the result

> `scripts/sweep.py`, `scripts/plot_sweeps.py` and the `artifacts/analysis/` figures they
> write are all tracked, so a clone can rerun the sweeps (each retrains the model ~90 times);
> the tables below record what those runs measured.

`scripts/sweep.py` retrains the model ~90 times, changing one setting at a time, and scores
every variant on the same held-out months. `scripts/plot_sweeps.py` renders the figures from
`sweep_results.json`, so the plots can be restyled without refitting.

| Figure | What it shows |
|---|---|
| `artifacts/analysis/split_date.png` | train/test split date vs error |
| `artifacts/analysis/train_fraction.png` | how much of the training month is enough |
| `artifacts/analysis/max_depth.png` | tree depth |
| `artifacts/analysis/max_iter.png` | boosting iterations |
| `artifacts/analysis/learning_rate.png` | learning rate |
| `artifacts/analysis/l2.png` | L2 regularisation |

![Train/test split date vs held-out error](artifacts/analysis/split_date.png)

What the sweeps actually say:

* **The current loop is insensitive to everything.** Its MAE sits between 0.042 and 0.061 A
  across all six knobs. That is not a tuning success; it says the physics baseline already
  explains the shape and the residual is close to this dataset's noise floor.
* **Split date barely matters for current, and dominates for oil.** The oil error swings from
  2.2 to 8.3 °C purely with where the split lands, because the test window moves across the
  seasons.
* **A third of the training month is enough.** `train_fraction` shows the current loop flat
  from 30 % of February onwards; adding more days does not buy accuracy.
* **The oil loop overfits with more trees — and the shipped model was wrong.** It is best at
  ~50 iterations and worse at 900, which contradicted the earlier one-week validation. Rather
  than pick whichever number looked good, `scripts/validate_oil_iters.py` re-checked the
  candidates on time-based validation only: seven expanding-origin folds inside February
  (2.44 at 50 vs 2.49 at 900) and the first unseen week of March (5.84 vs 7.20). 50 wins both,
  and the retrained model scores 4.12 °C / R² 0.18 against 4.47 °C / 0.07 for 900.

## Transfer learning: a second real compressor

The obvious next question for a prototype is whether the twin is reusable. `backend/transfer.py`
answers it against **MetroPT-2** — a different air-production unit on a different train
(Porto, April–July 2022, Zenodo record 7766691, CC BY 4.0, 1 Hz, same analogue sensor set).

Protocol: the MetroPT-3 twin is applied to the new machine, and the target is asked for
different amounts of data (2 hours to two weeks, sampled across the whole record). Every
variant is scored on the same day-interleaved holdout (every third calendar day).

Both fitted arms see the **same** k-day window and nothing else: the from-scratch model is
fitted on those windows alone, and the fine-tune layer is fitted on the same windows on top
of the transferred twin. Both also use the **same model capacity** — one set of
HistGradientBoosting hyper-parameters (400 trees, learning rate 0.06, depth 5, 15 leaves) —
so the comparison is about the rows and the target, not about one arm being given a smaller
or better-regularised model. Training the from-scratch model on the whole record and
comparing it with a fine-tune fitted on hours would not be a like-for-like comparison, so the
study does not do that; `models/transfer.json → protocol` records both rules and every curve
point carries `train_windows_both_arms`, the shared row count (`backend/transfer.py`
re-checks it).

| Target data | From scratch | Twin + fine-tune | Scratch MAE, running only | Transfer MAE, running only |
|---|---|---|---|---|
| 0 (zero-shot) | — | 0.958 A | — | 1.225 A |
| 0.5 day | 0.284 A | 0.311 A | **0.238 A** | 0.242 A |
| 1 day | 0.246 A | 0.295 A | 0.177 A | 0.175 A |
| 2 days | 0.229 A | 0.238 A | 0.162 A | 0.160 A |
| 3 days | 0.209 A | 0.219 A | **0.136 A** | 0.140 A |
| 7 days | 0.204 A | 0.201 A | 0.136 A | **0.123 A** |
| 14 days | 0.178 A | 0.174 A | 0.111 A | **0.107 A** |

Reference points: physics only scores 1.019 A overall (1.482 A on running windows), and
zero-shot transfer improves on that by 6 % overall and 17 % on running windows.

**The honest conclusion is that transfer does not shorten commissioning.** With equal capacity
the transferred twin is not better during the first days: at half a day it is level on running
windows (0.242 A against 0.238 A) and worse overall (0.311 A against 0.284 A), and at three
days it is behind (0.140 A against 0.136 A). It begins to pay once there is about a week of
target data — 0.123 A against 0.136 A on running windows at seven days, 10 % lower — and
keeps a small edge at two weeks (0.107 A against 0.111 A). The gain is modest and only the
seven-day difference is comfortably outside the run-to-run scatter of the boosting model.

**Why the overall error is a poor guide here, and why the source twin starts biased.** The
MetroPT-2 holdout is mostly idle: only 18.2 % of its windows are running, 56.1 % are stopped
and 25.7 % are idle-but-powered, with a mean current of 1.45 A (3.44 A running, 0.11 A
stopped). An overall MAE is therefore mostly a score on flat near-zero windows, which is why
the table reports the running-window column. The transferred twin also carries a bias from
the source machine on this target: applied with no target data it averages −0.95 A overall and
−1.22 A on running windows, predicting 2.22 A where the machine draws 3.44 A. That bias is
not a scale error — an affine remap fitted on the holdout itself still only reaches 1.11 A —
so the fine-tune layer has to spend part of its capacity undoing it, and with only hours of
target data (most of them idle) it cannot do so reliably. This is the mechanism behind the
first-days result above.

A previous release of this study gave the fine-tune layer a smaller model (250 trees, depth 4,
L2 0.5) and reported 0.197 A at half a day, which read as a large early transfer gain. That
number measured the smaller adapter, not the transfer; with capacity matched it does not
reproduce, and the curve above supersedes it.

Things that did **not** work, recorded because they are the usual failure modes:

* A two-coefficient affine adaptation layer was the first attempt and scored 1.09–1.19 A —
  worse than doing nothing. The new machine idles at 0.04 A and runs at 4 A, so a single
  scale and offset fitted on idle days cannot represent it.
* A one-number offset layer also failed for the same reason (1.13 A): a constant cannot
  follow a bimodal machine.
* An unequal comparison: giving the fine-tune layer a smaller model than the from-scratch arm
  made transfer look useful at half a day. It was a capacity difference, not a transfer gain.
* A chronological 70/30 split made the whole study look catastrophic — the early months are
  nearly all idle and the later ones are not, so it measured regime extrapolation, not data
  efficiency. Days are interleaved instead.
* The first version read `TP2` as compressor discharge pressure without checking. On
  MetroPT-2 `TP2` sits near zero while the machine is unloaded and `TP3` carries system
  pressure, so every idle window was scored as "compressing against 0 bar" and the physics
  error was nonsense. The loading state is now read from `TP2 > 5 bar`.

## Model improvement log

Everything below was measured on the same held-out split (February trains, March–September
tests); nothing was tuned against the test set except where stated.

| Attempt | Result | Kept? |
|---|---|---|
| Past-window context features (1-step, 1 h, 6 h lags and rolling means of current, oil, load, leak) | current 0.0553 vs 0.0541 baseline; oil 5.50 vs 5.37 | no — the residual is close to noise at 5-minute resolution |
| Deeper/longer trees on the same features | 0.0551 / 5.48 | no |
| Separate residual models for loaded and unloaded windows | 0.0583 vs 0.0541 | no — each model saw half the data |
| Randomised hyper-parameter search, validated on the last week of February | oil 5.31 (best of 10 configs); current preferred a config that then scored 0.058 on test | current: no; oil: yes |
| Online offset correction (exponential, 72 h half-life, past errors only) | oil 5.31 → **4.12**, R² −0.25 → **+0.18**; current 0.054 → 0.065 | oil: yes; current: no |
| Seasonal-aware physical baseline (ODE steady state) | 9.26 — worse than the integrated ODE | no |

The honest summary: the current loop was already near the noise floor of this dataset and
every added feature made it slightly worse, while the oil loop was under-fitted and then
biased by the season. The winning change was not a bigger model, it was letting the twin
correct itself against incoming measurements — which is what a twin in service does.

## Challenges faced

**The failure labels are late.** The four air-leak events are the operator's reports, not
the physical onset. Lead times (11.6–14 days) are therefore a lower bound, and the health
index is calibrated against reports rather than against ground truth.

**Ambient temperature is not measured.** The dataset logs the compressor, not the weather.
It is reconstructed from a seasonal model for the site, which is the single largest
assumption in the physics chain.

**One month of normal data.** The split recommended by the dataset authors gives February
for training and everything else for testing. That is honest, but February is the coldest,
quietest month: duty cycle, ambient and oil temperature all sit at their annual minima, so
the model is asked to extrapolate a regime it never saw. Trees cannot extrapolate a trend —
hence the online offset for the thermal loop.

**The oil energy balance is weakly identifiable from one month.** Sweeping the time constant
and solving for the remaining coefficients lands three of them on their bounds (ambient gain
0.30, base offset 70 K). The parameters are physically meaningless as fitted; the residual
model carries the loop. Fixing this needs more than one month of normal operation.

**R² punishes outliers.** The oil loop's R² was negative for a long time while its MAE was
improving, because a handful of fault-window spikes dominate the variance ratio. Reporting
only R² would have hidden a 17 % error improvement; reporting only MAE would have hidden
the drift. Both are shown.

**5-minute windows, not waveforms.** The source is a 10-second SCADA log, not 1 kHz
vibration, so bearing and valve faults are only visible through their slow signatures. No
amount of modelling recovers frequency content the log never recorded.

**Excel has an awkward streaming API.** A 50 000-row workbook written cell-by-cell through
openpyxl took 42 s and pinned memory; pandas' `to_excel` under xlsxwriter's `constant_memory`
writes columns out of order and silently loses every row but the last. The export writes rows
explicitly instead, which is fast and correct.

## Interface

The dashboard follows high-performance-HMI conventions rather than a dark "dashboard template"
look: a neutral light canvas, flat white surfaces separated by hairline rules, one steel-blue
accent, and colour reserved for state (green healthy, amber watch, red alarm) instead of used
decoratively. The Replay tab carries the one drawn view: a labelled air-production-unit
schematic whose readings are the dataset's own channels rather than decoration. Numbers are tabular so live values do not shift width, and every card is either a
KPI row, one dominant chart or a short table — the pattern used by Siemens Insights Hub asset
pages, AWS IoT TwinMaker panels and the Equinor dashboard guidelines.

## Limitations

* Ambient temperature is not logged in the dataset; it is reconstructed from a
  seasonal model for the site. Motor voltage (400 V) and power factor (0.86) are
  nameplate assumptions, not measurements.
* The oil thermal loop extrapolates poorly across seasons; it relies on the online offset
  correction, which needs a few days of measurements before it is useful.
* Failure labels are the operator's reports, which are later than the physical onset;
  "flagged before report" is therefore a lower bound on real lead time.
* The simulator is a lumped model — useful for scenarios and control studies, not for
  mechanical design.

## Project report

The submitted report is generated from one content source so the two files cannot drift:

```bash
python scripts/report_figures.py   # figures + stats.json into artifacts/report/
python scripts/report_docx.py      # Minor-Project-Report.docx (Times New Roman, editable)
python scripts/report_pdf.py       # Minor-Project-Report.pdf  (45 pages, fixed layout)
```

`scripts/report_text1.py` holds the front matter and Chapters 1-3, `scripts/report_text2.py`
Chapters 4-6, the bibliography and the appendix, both as plain block tuples. Open the DOCX in
Word and press F9 on the contents to fill the field; the PDF already carries a resolved
contents, list of figures and list of tables.

## What is in this repository

The whole working copy is tracked: the Streamlit app and the FastAPI service with the modules
behind it (`physics.py`, `cost.py`, `maintenance.py`, `simulate.py`, `transfer.py`, `train.py`,
`data_prep.py`, `export_static.py`), the browser dashboard in `frontend/` with its vendored
Chart.js, both window tables plus the second machine's, the trained `joblib` models and their
result files, the build scripts in `scripts/`, the exported single-file dashboard
(`TwinAPU-portable.html`, published as `site/index.html`), the deck, the technical note and the
report. Only the 1.5-million-row raw log is left out, because `scripts/fetch_data.sh` restores
it; nothing else has to be rebuilt to reproduce a number in the report.

## Live dashboards

Two views are published from this repository. The browser dashboard —
<https://twinapu-dashboard.onrender.com> — is the `frontend/` interface, the same page the
local FastAPI server renders; it is a static file, so it needs no Python and does not sleep.

`streamlit_app.py` is the second view: health index with the reported failures marked,
measured versus twin versus physics-only traces, the maintenance projection, the interactive
cost calculator and the transfer study. It reads the same `models/*.json` and `data/*.csv` as
the report, so the numbers on the page are the numbers in the report.

```bash
streamlit run streamlit_app.py
```

## Deployment

Both views are published from this repository on Render's free plan, and both redeploy on
every push to `main`:

| View | URL | Service |
|---|---|---|
| Browser dashboard (`frontend/`, the layout of the local FastAPI site) | <https://twinapu-dashboard.onrender.com> | static site `srv-dcbvjcd9fdbs73d38o70` |
| Streamlit report view | <https://twinapu-digital-twin.onrender.com> | web service `srv-dcbdc549v7es738dt1l0`, Singapore, 0.1 CPU / 512 MB |

The static site has no build step; it publishes `site/` exactly as committed, so
`site/index.html` is the page that loads. That file is generated, not hand-written:
`python backend/export_static.py` inlines the markup, the CSS, Chart.js, `engine.js` and a JSON
bundle of every `/api/*` response into one document, and writes the same bytes to
`TwinAPU-portable.html`. The browser therefore sees the dashboard the local
`uvicorn backend.app:app` server serves, with the cost and simulator endpoints evaluated in
JavaScript instead of Python. A change to `frontend/` reaches the site once the export is
rerun and pushed.

The Streamlit view is a separate service:

| Streamlit setting | Value |
|---|---|
| Runtime | Python (`python`) |
| Build command | `pip install -r requirements.txt` |
| Start command | `streamlit run streamlit_app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless true --browser.gatherUsageStats false` |
| Auto-deploy | every push to `main` |

Three things make the published page look like a local `streamlit run`:

* **Pinned versions.** `requirements.txt` fixes `streamlit==1.40.2`, `plotly==5.24.1`,
  `pandas==2.2.3` and `numpy==2.1.3`. A newer Streamlit renders the same script with a
  different chrome (tab styling, status widget, spacing), which is why the pins are exact
  rather than `>=`.
* **`.python-version` = `3.12.11`.** Render's default interpreter is 3.14, which has no
  `pandas 2.2.3` wheel; the file pins a version the pinned stack supports.
* **The pins only bind the Streamlit service.** The static site is plain HTML, so it is
  unaffected by them; the committed files are listed in *What is in this repository* above.

The service is on the free plan, so it sleeps after ~15 minutes idle and the first request
afterwards takes 30–50 s to wake. `/_stcore/health` answers `ok` once it is awake.

To redeploy elsewhere, point any Streamlit-capable host at `streamlit_app.py` with the same
`requirements.txt` and a Python 3.12 interpreter; no build step and no data download are
needed.
