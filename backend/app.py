"""
app.py -- FastAPI service for the reciprocating-compressor digital twin.

Serves three things from one process:
  * the twin's live state and history (real MetroPT-3 data)
  * the maintenance planner (health -> next service date)
  * the physics cost model and the what-if simulator

Run:  uvicorn app:app --host 0.0.0.0 --port 3001
"""
from __future__ import annotations

import io
import json
import pathlib
from datetime import datetime
from typing import Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from cost import CostInputs, evaluate as evaluate_cost
from maintenance import schedule as build_schedule
from physics import DEFAULT_SPEC, power_from_current
from simulate import SimConfig, compare_scenarios, simulate

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MODELS = ROOT / "models"
FRONTEND = ROOT / "frontend"

TARIFF = 0.16          # default USD/kWh, overridable from the UI
CO2_KG_PER_KWH = 0.42

app = FastAPI(title="Reciprocating Compressor Digital Twin", version="1.0")


# --------------------------------------------------------------------------
# artifacts
# --------------------------------------------------------------------------
def _load():
    art = joblib.load(MODELS / "twin.joblib")
    h = pd.read_csv(DATA / "health_timeseries.csv", parse_dates=["timestamp"])
    w = pd.read_csv(DATA / "windows_5min.csv", parse_dates=["timestamp"])
    extra = ["reservoirs", "reservoirs_min", "tp3", "dv_pressure", "h1", "run_frac",
             "ambient_c", "impulses"]
    m = h.merge(w[["timestamp"] + extra], on="timestamp", how="left").sort_values("timestamp")
    metrics = json.loads((MODELS / "metrics.json").read_text())
    return art, m, metrics


ART, M, METRICS = _load()
SPEC = ART["spec"]
GAIN = ART["gain"]
NOW = M["timestamp"].max()
LAST_MAINTENANCE = None
for f in METRICS["dataset"]["failures"]:
    if f.get("maintenance"):
        LAST_MAINTENANCE = f["maintenance"] if LAST_MAINTENANCE is None else max(LAST_MAINTENANCE, f["maintenance"])

M["power_kw"] = power_from_current(M["i_mean"], SPEC)


def _f(x, nd=3):
    """JSON-safe float."""
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return round(float(x), nd)


def _leak_pct(recent: pd.DataFrame) -> float:
    """Estimate leakage as a share of capacity from the receiver decay rate."""
    decay = float(recent["decay_bar_per_min"].median())      # bar/min while unloaded
    m_dot = (decay * 1e5 / 60.0) * SPEC.receiver_m3 / (287.05 * 298.0)   # kg/s
    m3_min = m_dot * 60.0 / 1.204
    return float(np.clip(100.0 * m3_min / max(SPEC.design_fad_m3_min, 1e-6), 0.0, 40.0))


def _cost_defaults(last7: pd.DataFrame, last24: pd.DataFrame, health: float) -> CostInputs:
    """Seed the cost model from what the twin actually observes right now."""
    capacity = float(SPEC.design_fad_m3_min)
    leak_pct = _leak_pct(last7)
    duty = float(last7["load_frac"].mean())
    demand = max(duty * capacity - leak_pct / 100.0 * capacity, 0.02)
    return CostInputs(
        tariff_usd_per_kwh=TARIFF,
        discharge_bar_g=float(last7["p_discharge_bar_g"].median()),
        inlet_temp_c=float(last24["ambient_c"].mean()) + 5.0,
        demand_m3_min=demand,
        capacity_m3_min=capacity,
        leakage_pct=leak_pct,
        degradation=float(np.clip((90.0 - health) / 90.0, 0.0, 1.0)),
    )


def _window(df: pd.DataFrame) -> dict:
    energy = float((df["power_kw"] * (5.0 / 60.0)).sum())
    return {
        "n": int(len(df)),
        "energy_kwh": _f(energy, 2),
        "avg_kw": _f(df["power_kw"].mean(), 3),
        "cost_usd": _f(energy * TARIFF, 2),
        "co2_kg": _f(energy * CO2_KG_PER_KWH, 1),
        "duty_pct": _f(100 * df["load_frac"].mean(), 1),
        "cycles_per_hour": _f(df["cycles_per_hour"].mean(), 1),
        "oil_c": _f(df["oil_t"].mean(), 1),
        "current_a": _f(df["i_mean"].mean(), 2),
        "discharge_bar_g": _f(df["p_discharge_bar_g"].median(), 2),
        "leak_bar_per_min": _f(df["decay_bar_per_min"].median(), 4),
        "twin_error_a": _f((df["i_mean"] - df["pred_current"]).abs().mean(), 4),
        "health": _f(df["health"].mean(), 1),
    }


# --------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------
@app.get("/api/healthz")
def healthz():
    return {"status": "ok", "windows": int(len(M)), "as_of": str(NOW)}


@app.get("/api/overview")
def overview():
    last24 = M[M["timestamp"] > NOW - pd.Timedelta(hours=24)]
    last7 = M[M["timestamp"] > NOW - pd.Timedelta(days=7)]
    last30 = M[M["timestamp"] > NOW - pd.Timedelta(days=30)]
    live = M.iloc[-1]
    sched = build_schedule(M, METRICS, LAST_MAINTENANCE)

    hist = (last30.set_index("timestamp")["health"].resample("1h").mean().dropna())
    comp = {
        "leak": _f(last24["health_leak"].mean(), 1),
        "duty": _f(last24["health_duty"].mean(), 1),
        "thermal": _f(last24["health_thermal"].mean(), 1),
        "electrical": _f(last24["health_elec"].mean(), 1),
    }
    cost_live = evaluate_cost(_cost_defaults(last7, last24, sched["health"]))

    return {
        "asset": {
            "id": "APU-01",
            "name": "Reciprocating Air Compressor",
            "site": "Metro train air production unit",
            "type": SPEC.name,
            "rated_kw": _f(SPEC.unloaded_power_kw + 2.2, 1),
            "design_fad_m3_min": SPEC.design_fad_m3_min,
            "rated_current_a": 7.0,
            "receiver_m3": SPEC.receiver_m3,
            "control_band_bar": [SPEC.load_bar_g, SPEC.unload_bar_g],
        },
        "as_of": str(NOW),
        "live": {
            "current_a": _f(live["i_mean"], 2),
            "predicted_current_a": _f(live["pred_current"], 2),
            "physics_current_a": _f(live["phys_current"], 2),
            "oil_c": _f(live["oil_t"], 1),
            "predicted_oil_c": _f(live["pred_oil"], 1),
            "discharge_bar_g": _f(live["p_discharge_bar_g"], 2),
            "receiver_bar_g": _f(live["reservoirs"] - 1.01325, 2),
            "loaded": bool(live["load_frac"] > 0.5),
            "duty_pct_24h": _f(100 * last24["load_frac"].mean(), 1),
            "health": _f(live["health"], 1),
            "health_24h": _f(last24["health"].mean(), 1),
        },
        "kpis": {
            "health": _f(sched["health"], 1),
            "health_basis": "7-day mean",
            "health_components": comp,
            "status": sched["label"],
            "risk": sched["risk"],
            "duty_pct": _f(100 * last24["load_frac"].mean(), 1),
            "current_24h": _f(last24["i_mean"].mean(), 2),
            "predicted_current_24h": _f(last24["pred_current"].mean(), 2),
            "cycles_per_hour": _f(last24["cycles_per_hour"].mean(), 1),
            "leak_pct": _f(_leak_pct(last7), 1),
            "leak_bar_per_min": _f(last7["decay_bar_per_min"].median(), 4),
            "twin_error_a": _f((last24["i_mean"] - last24["pred_current"]).abs().mean(), 4),
            "twin_error_pct": _f(100 * (last24["i_mean"] - last24["pred_current"]).abs().mean()
                                 / max(last24["i_mean"].mean(), 1e-6), 1),
            "energy_24h_kwh": _f(_window(last24)["energy_kwh"], 2),
            "cost_24h_usd": _f(_window(last24)["cost_usd"], 2),
            "cost_per_year_usd": cost_live["cost"]["per_year_usd"],
            "co2_kg_24h": _f(_window(last24)["co2_kg"], 1),
            "specific_power": cost_live["cycle"]["specific_power_kw_per_m3min"],
        },
        "maintenance": {
            "planned_date": sched["planned_date"],
            "plan_reason": sched["plan_reason"],
            "days_to_service": sched["planned_days"],
            "days_to_critical": sched["days_to_critical"],
            "rul_days": sched["rul_days"],
            "risk": sched["risk"],
            "label": sched["label"],
            "trend_per_day": sched["trend_per_day"],
            "last_maintenance": LAST_MAINTENANCE,
            "reasons": sched["reasons"][:2],
        },
        "history": {
            "30d": [{"t": str(ts), "health": _f(v, 1)} for ts, v in hist.items()],
        },
        "dataset": {
            "name": METRICS["dataset"]["dataset"],
            "source": METRICS["dataset"]["source"],
            "license": METRICS["dataset"]["license"],
            "raw_rows": METRICS["dataset"]["raw_rows"],
            "span": METRICS["dataset"]["raw_span"],
            "failures": len(METRICS["dataset"]["failures"]),
        },
    }


@app.get("/api/timeseries")
def timeseries(hours: int = Query(168, ge=1, le=5000), max_points: int = 480):
    start = NOW - pd.Timedelta(hours=hours)
    df = M[M["timestamp"] >= start]
    if df.empty:
        raise HTTPException(404, "no data in range")
    step = max(int(np.ceil(len(df) / max_points)), 1)
    d = df.iloc[::step]
    return {
        "from": str(df["timestamp"].min()),
        "to": str(df["timestamp"].max()),
        "step_minutes": int(step * 5),
        "points": [{
            "t": str(r.timestamp),
            "health": _f(r.health, 1),
            "current": _f(r.i_mean, 2),
            "current_pred": _f(r.pred_current, 2),
            "current_physics": _f(r.phys_current, 2),
            "oil": _f(r.oil_t, 1),
            "oil_pred": _f(r.pred_oil, 1),
            "oil_physics": _f(r.phys_oil_c, 1),
            "discharge": _f(r.p_discharge_bar_g, 2),
            "receiver": _f(r.reservoirs - 1.01325, 2),
            "load": _f(r.load_frac, 2),
            "leak": _f(r.decay_bar_per_min, 4),
        } for r in d.itertuples()],
        "failures": [{"start": f["start"], "end": f["end"], "type": f["type"]}
                     for f in METRICS["dataset"]["failures"]],
    }


@app.get("/api/replay")
def replay(start: Optional[str] = None, end: Optional[str] = None,
           step_minutes: int = Query(5, ge=5, le=120),
           max_points: int = Query(2000, ge=50, le=20000)):
    """
    Historical windows for the replay panel: the twin rewound over a chosen range.

    The dashboard walks these points one at a time at a rate the operator sets, so the
    panels show what the twin said window by window instead of a finished chart. Every
    point carries the same fields as /api/timeseries plus the load state, so the live
    trace and the measured-vs-twin comparison are read from one array.
    """
    try:
        lo = pd.to_datetime(start) if start else NOW - pd.Timedelta(days=7)
        hi = pd.to_datetime(end) if end else NOW
    except (ValueError, TypeError):
        raise HTTPException(400, "start/end must be ISO timestamps")
    if hi <= lo:
        raise HTTPException(400, "end must be after start")

    df = M[(M["timestamp"] >= lo) & (M["timestamp"] <= hi)]
    if df.empty:
        raise HTTPException(404, "no windows in range")
    stride = max(int(round(step_minutes / 5.0)), 1)       # windows are 5 minutes wide
    df = df.iloc[::stride]
    while len(df) > max_points:                           # thin further rather than truncate
        df = df.iloc[::2]
        stride *= 2

    return {
        "from": str(df["timestamp"].min()),
        "to": str(df["timestamp"].max()),
        "step_minutes": int(stride * 5),
        "window_minutes": 5,
        "available": {"from": str(M["timestamp"].min()), "to": str(NOW)},
        "points": [{
            "t": str(r.timestamp),
            "current": _f(r.i_mean, 2),
            "current_pred": _f(r.pred_current, 2),
            "current_physics": _f(r.phys_current, 2),
            "oil": _f(r.oil_t, 1),
            "oil_pred": _f(r.pred_oil, 1),
            "discharge": _f(r.p_discharge_bar_g, 2),
            "tp3": _f(r.tp3, 2),
            "dv": _f(r.dv_pressure, 2),
            "receiver": _f(r.reservoirs - 1.01325, 2),
            "load": _f(r.load_frac, 2),
            "leak": _f(r.decay_bar_per_min, 4),
            "health": _f(r.health, 1),
        } for r in df.itertuples()],
        "failures": [{"start": f["start"], "end": f["end"], "type": f["type"]}
                     for f in METRICS["dataset"]["failures"]],
    }


@app.get("/api/maintenance")
def maintenance():
    return build_schedule(M, METRICS, LAST_MAINTENANCE)


class CostRequest(BaseModel):
    tariff_usd_per_kwh: Optional[float] = Field(None, ge=0, le=5)
    hours_per_day: Optional[float] = Field(None, ge=0, le=24)
    days_per_month: Optional[float] = Field(None, ge=1, le=31)
    discharge_bar_g: Optional[float] = Field(None, ge=4, le=16)
    inlet_temp_c: Optional[float] = Field(None, ge=-10, le=60)
    demand_m3_min: Optional[float] = Field(None, ge=0, le=20)
    capacity_m3_min: Optional[float] = Field(None, ge=0.05, le=50)
    leakage_pct: Optional[float] = Field(None, ge=0, le=60)
    maintenance_cost_usd: Optional[float] = Field(None, ge=0)
    maintenance_interval_days: Optional[float] = Field(None, ge=1, le=730)
    degradation: Optional[float] = Field(None, ge=0, le=1)


@app.post("/api/cost")
def cost(req: CostRequest):
    last7 = M[M["timestamp"] > NOW - pd.Timedelta(days=7)]
    last24 = M[M["timestamp"] > NOW - pd.Timedelta(hours=24)]
    defaults = _cost_defaults(last7, last24, float(last24["health"].mean()))
    data = {k: v for k, v in req.model_dump().items() if v is not None}
    out = evaluate_cost(CostInputs(**{**defaults.__dict__, **data}))
    out["defaults"] = defaults.__dict__
    out["live_reference"] = {
        "discharge_bar_g": _f(last7["p_discharge_bar_g"].median(), 2),
        "inlet_temp_c": _f(last24["ambient_c"].mean() + 5.0, 1),
        "leakage_pct": _f(_leak_pct(last7), 1),
        "health": _f(last24["health"].mean(), 1),
    }
    return out


class SimRequest(BaseModel):
    days: float = Field(3.0, ge=0.5, le=30)
    leak_area_mm2: float = Field(0.08, ge=0, le=6)
    fouling: float = Field(0.12, ge=0, le=1)
    ambient_c: float = Field(22.0, ge=-5, le=45)
    demand_m3_min: float = Field(0.06, ge=0, le=3)
    tariff_usd_per_kwh: float = Field(TARIFF, ge=0, le=5)
    seed: int = 7
    compare: bool = True


@app.post("/api/simulate")
def run_simulation(req: SimRequest):
    cfg = SimConfig(days=req.days, leak_area_mm2=req.leak_area_mm2, fouling=req.fouling,
                    ambient_c=req.ambient_c, demand_m3_min=req.demand_m3_min,
                    tariff_usd_per_kwh=req.tariff_usd_per_kwh, seed=req.seed)
    out = simulate(cfg)
    out["comparison"] = compare_scenarios(cfg)["delta"] if req.compare else None
    return out


@app.get("/api/model")
def model_card():
    return {"metrics": METRICS, "calibration": METRICS["physics_calibration"],
            "twin_gain": GAIN}


@app.get("/api/transfer")
def transfer_study():
    """From-scratch vs transfer on the second compressor (MetroPT-2)."""
    p = MODELS / "transfer.json"
    if not p.exists():
        raise HTTPException(404, "transfer study not built: run backend/transfer.py")
    return json.loads(p.read_text())


@app.get("/api/dataset")
def dataset():
    return METRICS["dataset"]


# --------------------------------------------------------------------------
# Excel export of the predicted output
# --------------------------------------------------------------------------
EXPORT_COLUMNS = [
    ("timestamp", "Window start", "yyyy-mm-dd hh:mm", 19),
    ("i_mean", "Current measured (A)", "0.000", 16),
    ("phys_current", "Current physics (A)", "0.000", 16),
    ("pred_current", "Current twin (A)", "0.000", 15),
    ("err_current", "Current error (A)", "0.000", 15),
    ("oil_t", "Oil measured (C)", "0.00", 15),
    ("phys_oil_c", "Oil physics (C)", "0.00", 15),
    ("pred_oil", "Oil twin (C)", "0.00", 13),
    ("err_oil", "Oil error (C)", "0.00", 13),
    ("oil_t_24h", "Oil 24 h mean (C)", "0.00", 15),
    ("p_discharge_bar_g", "Discharge (bar g)", "0.00", 15),
    ("reservoirs", "Receiver (bar)", "0.00", 14),
    ("load_frac", "Load fraction", "0.00", 13),
    ("decay_bar_per_min", "Leak decay (bar/min)", "0.0000", 17),
    ("health", "Health index", "0.0", 12),
    ("health_leak", "Health - leak", "0.0", 12),
    ("health_duty", "Health - duty", "0.0", 12),
    ("health_thermal", "Health - thermal", "0.0", 14),
    ("health_elec", "Health - electrical", "0.0", 16),
    ("fault", "Reported fault", "0", 13),
]

HEAD_BG = "#33475B"


def _header(ws, wb, cols) -> None:
    """Write the styled header row and set per-column width and number format."""
    head = wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": HEAD_BG,
                          "font_size": 10, "valign": "vcenter"})
    ws.write_row(0, 0, [c[1] for c in cols], head)
    for i, (_k, _l, fmt, width) in enumerate(cols):
        ws.set_column(i, i, width, wb.add_format({"num_format": fmt}))
    ws.freeze_panes(1, 0)
    ws.autofilter(0, 0, 0, len(cols) - 1)
    ws.set_row(0, 18)


@app.get("/api/export.xlsx")
def export_xlsx(days: int = Query(0, ge=0, le=400)):
    """
    Predicted output as a workbook.

    Sheet 1 is every analysis window: what the sensors measured, what the physics
    model says, what the hybrid twin says, the residual and the health breakdown.
    Sheet 2 rolls it up per day (energy, cost, twin error). Sheet 3 carries the
    model card so the numbers can be checked without opening the app.
    """
    d = M if days <= 0 else M[M["timestamp"] >= NOW - pd.Timedelta(days=days)].copy()
    if d.empty:
        raise HTTPException(404, "no data in range")

    d["err_current"] = d["i_mean"] - d["pred_current"]
    d["err_oil"] = d["oil_t"] - d["pred_oil"]
    d = d.sort_values("timestamp")
    if "oil_t_24h" not in d:
        d["oil_t_24h"] = None
    out = d[[c[0] for c in EXPORT_COLUMNS]].copy()

    day = (d.set_index("timestamp").resample("1D").agg(
        energy_kwh=("power_kw", lambda s: float(s.sum()) * 5.0 / 60.0),
        current_mean=("i_mean", "mean"),
        current_twin=("pred_current", "mean"),
        current_mae=("err_current", lambda s: float(s.abs().mean())),
        oil_mean=("oil_t", "mean"),
        oil_twin=("pred_oil", "mean"),
        oil_mae=("err_oil", lambda s: float(s.abs().mean())),
        duty_pct=("load_frac", lambda s: 100.0 * float(s.mean())),
        leak=("decay_bar_per_min", "median"),
        health=("health", "mean"),
        faults=("fault", "sum"),
    ).reset_index())
    day["cost_usd"] = day["energy_kwh"] * TARIFF
    day["day"] = day["timestamp"].dt.date
    day_cols = [
        ("day", "Day", "yyyy-mm-dd", 12),
        ("energy_kwh", "Energy (kWh)", "0.000", 14),
        ("cost_usd", "Cost (USD)", "0.000", 12),
        ("current_mean", "Current mean (A)", "0.000", 17),
        ("current_twin", "Current twin (A)", "0.000", 16),
        ("current_mae", "Current MAE (A)", "0.000", 16),
        ("oil_mean", "Oil mean (C)", "0.00", 13),
        ("oil_twin", "Oil twin (C)", "0.00", 13),
        ("oil_mae", "Oil MAE (C)", "0.00", 13),
        ("duty_pct", "Duty (%)", "0.0", 11),
        ("leak", "Leak (bar/min)", "0.00000", 15),
        ("health", "Health", "0.0", 10),
        ("faults", "Fault windows", "0", 14),
    ]
    day_out = day[[c[0] for c in day_cols]].copy()

    card = []
    for key, label in (("current_model", "Motor current (A)"),
                       ("oil_model", "Oil temperature (C)")):
        block = METRICS[key]
        for name, m in (("Physics only", block["physics_only"]),
                        ("ML only", block["ml_only"]),
                        ("Physics + ML (hybrid)", block["hybrid"])):
            card.append([label, name, m["mae"], m["rmse"], m["mape_pct"], m["r2"], m["bias"]])
        if block.get("hybrid_static"):
            m = block["hybrid_static"]
            card.append([label, "Hybrid, before online offset",
                         m["mae"], m["rmse"], m["mape_pct"], m["r2"], m["bias"]])
        card.append([])
    card.append(["Train windows", METRICS["current_model"]["n_train"]])
    card.append(["Test windows", METRICS["current_model"]["n_test"]])
    card.append(["Train period", "2020-02-01 to 2020-03-01"])
    card.append(["Test period", f"{METRICS['current_model']['test_window'][0]} to "
                                f"{METRICS['current_model']['test_window'][1]}"])
    card.append(["Dataset", METRICS["dataset"]["dataset"]])
    card.append(["Source", METRICS["dataset"]["source"]])
    card.append(["Licence", METRICS["dataset"]["license"]])
    card.append([])
    card.append(["Held-out MAE by month"])
    card.append(["Month", "Current (A)", "Oil (C)"])
    cur_by = {x["month"]: x["mae"] for x in METRICS["current_model"]["error_by_month"]}
    oil_by = {x["month"]: x["mae"] for x in METRICS["oil_model"]["error_by_month"]}
    for mon in sorted(set(cur_by) | set(oil_by)):
        card.append([mon, cur_by.get(mon), oil_by.get(mon)])

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter",
                        engine_kwargs={"options": {"constant_memory": True}}) as xw:
        wb = xw.book
        # constant_memory streams rows to disk in order, so the values are written row by
        # row here instead of through pandas (which writes columns out of order and loses
        # everything but the last row in this mode)
        ws = wb.add_worksheet("Predictions")
        _header(ws, wb, EXPORT_COLUMNS)
        for i, (_k, _l, fmt, _w) in enumerate(EXPORT_COLUMNS):
            ws.set_column(i, i, _w, wb.add_format({"num_format": fmt}))
        for n, row in enumerate(out.itertuples(index=False, name=None), start=1):
            ws.write_row(n, 0, [None if (isinstance(v, float) and not np.isfinite(v)) else v
                                for v in row])
        ws.autofilter(0, 0, len(out), len(EXPORT_COLUMNS) - 1)
        ws.freeze_panes(1, 0)

        wsd = wb.add_worksheet("Daily summary")
        _header(wsd, wb, day_cols)
        for i, (_k, _l, fmt, _w) in enumerate(day_cols):
            wsd.set_column(i, i, _w, wb.add_format({"num_format": fmt}))
        for n, row in enumerate(day_out.itertuples(index=False, name=None), start=1):
            wsd.write_row(n, 0, [None if (isinstance(v, float) and not np.isfinite(v)) else v
                                 for v in row])
        wsd.autofilter(0, 0, len(day_out), len(day_cols) - 1)
        wsd.freeze_panes(1, 0)

        wsm = wb.add_worksheet("Model performance")
        head = wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": HEAD_BG,
                              "font_size": 10, "valign": "vcenter"})
        wsm.write_row(0, 0, ["Target", "Approach", "MAE", "RMSE", "MAPE (%)", "R2", "Bias"], head)
        for i, w in enumerate([22, 32, 11, 11, 12, 10, 11]):
            wsm.set_column(i, i, w)
        wsm.freeze_panes(1, 0)
        for n, row in enumerate(card, start=1):
            wsm.write_row(n, 0, row)

    buf.seek(0)
    span = f"{d['timestamp'].min():%Y%m%d}-{d['timestamp'].max():%Y%m%d}"
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="TwinAPU_predictions_{span}.xlsx"',
            "Content-Length": str(buf.getbuffer().nbytes),
        },
    )


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html")


app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="static")
