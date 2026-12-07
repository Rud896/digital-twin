"""
streamlit_app.py -- web view of the TwinAPU digital twin.

This is the deployment front end: it reads the same artifacts the report and the
FastAPI service use (metrics.json, transfer.json and the five-minute window
table) and recomputes the cost model and the maintenance schedule in-process,
so nothing here is a mock-up or a screenshot.

Deploy:  streamlit run streamlit_app.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from cost import CostInputs, evaluate  # noqa: E402
from maintenance import schedule as build_schedule  # noqa: E402

BLUE = "#2f6f9f"
GREY = "#5b6b7b"
RULE = "#d8dee6"
AMBER = "#c98a1e"
RED = "#b4453c"

st.set_page_config(page_title="TwinAPU — compressor digital twin",
                   page_icon="⚙️", layout="wide")


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load():
    h = pd.read_csv(ROOT / "data" / "health_timeseries.csv", parse_dates=["timestamp"])
    metrics = json.loads((ROOT / "models" / "metrics.json").read_text())
    transfer = json.loads((ROOT / "models" / "transfer.json").read_text())
    return h, metrics, transfer


H, METRICS, TRANSFER = load()
NOW = H["timestamp"].max()


def last_maintenance() -> str | None:
    dates = [f["maintenance"] for f in METRICS["dataset"]["failures"] if f.get("maintenance")]
    return max(dates) if dates else None


SCHED = build_schedule(H, METRICS, last_maintenance())


def num(x, nd=1, dash="—"):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return dash
    return f"{x:,.{nd}f}"


def base_fig(title: str, y_title: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color="#26343f"), x=0),
        height=340, margin=dict(l=10, r=10, t=40, b=10),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Inter, Helvetica, Arial", size=12, color="#26343f"),
        legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)),
        yaxis=dict(title=y_title, gridcolor=RULE, zeroline=False),
        xaxis=dict(gridcolor="white", showline=True, linecolor=RULE),
        hovermode="x unified",
    )
    return fig


def fault_bands(fig: go.Figure, height: float = 100) -> go.Figure:
    for f in METRICS["dataset"]["failures"]:
        fig.add_vrect(x0=f["start"], x1=f["end"], fillcolor="#f0d9d5", opacity=0.55,
                      line_width=0, layer="below")
        fig.add_annotation(x=f["start"], y=height, text=f["type"], showarrow=False,
                           font=dict(size=9, color=RED), yanchor="bottom", xanchor="left")
    return fig


# --------------------------------------------------------------------------
# page
# --------------------------------------------------------------------------
st.title("Digital twin of a reciprocating air compressor")
st.caption(
    f"MetroPT-3 air production unit · {METRICS['dataset']['windows']:,} five-minute windows · "
    f"{METRICS['dataset']['raw_rows']:,} raw samples · record ends {NOW:%d %b %Y %H:%M}"
)

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Health index", num(SCHED["health"]), f"{num(SCHED['trend_per_day'], 2)}/day")
k2.metric("Status", SCHED["label"])
k3.metric("Next service", f"{num(SCHED['planned_days'], 0)} d",
          SCHED["plan_reason"].replace("_", " "))
last24 = H[H["timestamp"] > NOW - pd.Timedelta(hours=24)]
k4.metric("Duty (24 h)", f"{100 * last24['load_frac'].mean():.1f} %")
k5.metric("Twin error (24 h)",
          f"{np.abs(last24['i_mean'] - last24['pred_current']).mean():.3f} A")
last7 = H[H["timestamp"] > NOW - pd.Timedelta(days=7)]
k6.metric("Receiver decay", f"{last7['decay_bar_per_min'].median():.4f} bar/min")

tabs = st.tabs(["Health", "Twin vs measurement", "Maintenance", "Energy & cost",
                "Transfer", "Report & data"])

# --- health ---------------------------------------------------------------
with tabs[0]:
    fig = base_fig("Health index over the record, 6-hour means", "health (0-100)")
    daily = H.set_index("timestamp")["health"].resample("6h").mean().dropna()
    fig.add_scatter(x=daily.index, y=daily.values, mode="lines", name="health index",
                    line=dict(color=BLUE, width=1.4))
    fig.add_hline(y=METRICS["health"]["threshold_service"], line_dash="dash",
                  line_color=AMBER, annotation_text="service threshold (60)")
    fig.add_hline(y=METRICS["health"]["threshold_critical"], line_dash="dot",
                  line_color=RED, annotation_text="critical (40)")
    fault_bands(fig, 102)
    fig.update_yaxes(range=[0, 105])
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("What the index is made of")
        comp = METRICS["health"]["components"]
        rows = [
            ("Air-tightness", comp["leak"]["median"], comp["leak"]["p95"], comp["weights"]["leak"]),
            ("Duty cycle", comp["duty"]["median"], comp["duty"]["p95"], comp["weights"]["duty"]),
            ("Electrical deviation", comp["electrical_abs_dev"]["median"],
             comp["electrical_abs_dev"]["p95"], comp["weights"]["electrical"]),
            ("Thermal", None, None, comp["weights"]["thermal"]),
        ]
        st.dataframe(pd.DataFrame(rows, columns=["term", "median", "p95", "weight"]),
                     hide_index=True, use_container_width=True)
        st.caption("The index is the weighted sum of four normalised terms. Leak and duty are "
                   "shaped by a decay constant; the thermal term comes from the oil model.")
    with c2:
        st.subheader("Detection on the four reported failures")
        det = pd.DataFrame(METRICS["health"]["failure_detection"])[
            ["type", "start", "detected_early_hours", "min_health_in_window"]]
        det.columns = ["failure", "reported", "flagged before report (h)", "min health"]
        det["reported"] = pd.to_datetime(det["reported"]).dt.strftime("%d %b %Y")
        st.dataframe(det, hide_index=True, use_container_width=True)
        st.caption(
            f"{METRICS['health']['fraction_below_threshold_fault_pct']:.1f} % of the windows "
            f"inside these failures fall below 60; on the training month the index never does "
            f"(mean {METRICS['health']['normal_month_mean']}, 5th percentile "
            f"{METRICS['health']['normal_month_p05']})."
        )

# --- twin accuracy --------------------------------------------------------
with tabs[1]:
    span = st.radio("Window", ["7 days", "30 days", "whole record"], horizontal=True,
                    index=1)
    hours = {"7 days": 168, "30 days": 720, "whole record": 10 ** 6}[span]
    d = H[H["timestamp"] > NOW - pd.Timedelta(hours=hours)]

    fig = base_fig(f"Motor current — measured, hybrid twin and physics-only ({span})", "A")
    fig.add_scatter(x=d["timestamp"], y=d["i_mean"], name="measured", mode="lines",
                    line=dict(color=GREY, width=0.9))
    fig.add_scatter(x=d["timestamp"], y=d["pred_current"], name="hybrid twin", mode="lines",
                    line=dict(color=BLUE, width=1.0))
    fig.add_scatter(x=d["timestamp"], y=d["phys_current"], name="physics only", mode="lines",
                    line=dict(color="#9fb3c4", width=0.9))
    st.plotly_chart(fig, use_container_width=True)

    fig = base_fig(f"Oil temperature — measured, hybrid twin and physics-only ({span})", "°C")
    fig.add_scatter(x=d["timestamp"], y=d["oil_t"], name="measured", mode="lines",
                    line=dict(color=GREY, width=0.9))
    fig.add_scatter(x=d["timestamp"], y=d["pred_oil"], name="hybrid twin", mode="lines",
                    line=dict(color=BLUE, width=1.0))
    fig.add_scatter(x=d["timestamp"], y=d["phys_oil_c"], name="physics only", mode="lines",
                    line=dict(color="#9fb3c4", width=0.9))
    st.plotly_chart(fig, use_container_width=True)

    cm, om = METRICS["current_model"], METRICS["oil_model"]
    rows = []
    for label, key in (("Physics only", "physics_only"), ("Data only", "ml_only"),
                       ("Hybrid twin", "hybrid")):
        rows.append([label, cm[key]["mae"], cm[key]["rmse"], cm[key]["r2"],
                     om[key]["mae"], om[key]["rmse"], om[key]["r2"]])
    tbl = pd.DataFrame(rows, columns=["model", "current MAE (A)", "current RMSE", "current R²",
                                      "oil MAE (°C)", "oil RMSE", "oil R²"])
    st.subheader("Held-out accuracy, March–September 2020")
    st.dataframe(tbl.style.format({
        "current MAE (A)": "{:.4f}", "current RMSE": "{:.4f}", "current R²": "{:.4f}",
        "oil MAE (°C)": "{:.2f}", "oil RMSE": "{:.2f}", "oil R²": "{:.3f}"}),
        hide_index=True, use_container_width=True)
    st.caption(
        f"The hybrid cuts the current error by {cm['improvement_vs_physics_pct']:.1f} % against "
        f"the physical model and {cm['improvement_vs_ml_pct']:.1f} % against the same "
        f"boosted trees trained without the physics estimate."
    )

# --- maintenance ----------------------------------------------------------
with tabs[2]:
    c1, c2, c3 = st.columns(3)
    c1.metric("Health (7-day mean)", num(SCHED["health"]))
    c2.metric("Planned service", SCHED["planned_date"] or "not projected",
              f"{num(SCHED['planned_days'], 0)} days")
    c3.metric("Remaining useful life", f"{num(SCHED['rul_days'], 0)} d")

    st.write("**Why this date.** " + " ".join(SCHED["reasons"]))

    comp = pd.DataFrame(SCHED["components"])[
        ["name", "score", "trend_per_day", "state", "action"]]
    comp.columns = ["subsystem", "score", "trend / day", "state", "recommended action"]
    st.dataframe(comp, hide_index=True, use_container_width=True)

    fig = base_fig("Health trajectory, 30-day projection", "health")
    proj = pd.DataFrame(SCHED["projection"])
    fig.add_scatter(x=pd.to_datetime(proj["date"]), y=proj["health"], mode="lines",
                    name="projection", line=dict(color=AMBER, width=1.6))
    fig.add_hline(y=60, line_dash="dash", line_color=RED,
                  annotation_text="service threshold")
    st.plotly_chart(fig, use_container_width=True)

    mon = pd.DataFrame(METRICS["health"]["monthly"])
    mon.columns = ["month", "health", "duty %", "oil °C", "current A", "decay bar/min"]
    st.subheader("Monthly summary of the record")
    st.dataframe(mon, hide_index=True, use_container_width=True)

# --- cost -----------------------------------------------------------------
with tabs[3]:
    st.caption(
        "The cost is not read off a nameplate: the twin builds the power draw from the "
        "thermodynamic operating point, adds the part-load penalty of load/unload control, "
        "the leak share and the maintenance amortisation. Defaults are the industrial "
        "scenario of the report, not the metro record's own duty."
    )
    c1, c2, c3 = st.columns(3)
    tariff = c1.slider("Tariff (USD/kWh)", 0.04, 0.40, 0.16, 0.01)
    demand = c2.slider("Air demand (m³/min FAD)", 0.02, 0.45, 0.30, 0.01)
    leak = c3.slider("Leakage (% of capacity)", 0.0, 30.0, 8.0, 0.5)
    c4, c5, c6 = st.columns(3)
    p_dis = c4.slider("Discharge pressure (bar g)", 6.0, 12.0, 9.5, 0.1)
    t_in = c5.slider("Inlet temperature (°C)", 5.0, 45.0, 30.0, 1.0)
    hours_day = c6.slider("Operating hours per day", 4.0, 24.0, 16.0, 0.5)

    out = evaluate(CostInputs(tariff_usd_per_kwh=tariff, discharge_bar_g=p_dis,
                              inlet_temp_c=t_in, demand_m3_min=demand,
                              leakage_pct=leak, hours_per_day=hours_day))

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Average power", f"{out['power']['average_kw']:.2f} kW")
    m2.metric("Energy per year", f"{out['energy']['kwh_per_year']:,.0f} kWh")
    m3.metric("Energy cost", f"${out['cost']['per_year_usd']:,.0f}/yr")
    m4.metric("Total incl. maintenance", f"${out['totals']['total_cost_per_year_usd']:,.0f}/yr")

    rows = [
        ("Pressure ratio", num(out["cycle"]["pressure_ratio"], 2)),
        ("Volumetric efficiency", num(out["cycle"]["eta_volumetric"], 3)),
        ("Specific power", f"{out['cycle']['specific_power_kw_per_m3min']:.2f} kW per m³/min"),
        ("Loaded / unloaded power",
         f"{out['power']['loaded_kw']:.2f} / {out['power']['unloaded_kw']:.2f} kW"),
        ("Duty cycle", f"{out['power']['duty_cycle_pct']:.1f} %"),
        ("Idling / stopped", f"{out['power']['idle_pct']:.1f} % / {out['power']['stopped_pct']:.1f} %"),
        ("Cost per 1000 m³ useful", f"${out['cost']['per_1000_m3_useful_usd']:.2f}"),
        ("Leak waste per year", f"${out['cost']['leak_waste_per_year_usd']:,.0f}"),
        ("Unload loss per year", f"${out['cost']['unload_loss_per_year_usd']:,.0f}"),
        ("Maintenance per year", f"${out['maintenance']['cost_per_year_usd']:,.0f}"),
        ("CO₂ per year", f"{out['totals']['co2_kg_per_year']:,.0f} kg"),
    ]
    st.dataframe(pd.DataFrame(rows, columns=["quantity", "value"]), hide_index=True,
                 use_container_width=True)

    st.write(
        f"One bar less discharge pressure saves about "
        f"${out['sensitivity']['saving_per_bar_pressure_usd_year']:,.0f} a year at this duty; "
        f"repairing the leak would bring the energy bill to "
        f"${out['sensitivity']['cost_if_leak_fixed_usd_year']:,.0f}."
    )

# --- transfer -------------------------------------------------------------
with tabs[4]:
    st.caption(
        f"Same pipeline, second machine: {TRANSFER['source']['dataset']} → "
        f"{TRANSFER['source']['target']} ({TRANSFER['target_windows']:,} windows, "
        f"{TRANSFER['target_holdout_windows']:,} held out)."
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Physics only", f"{TRANSFER['physics_only']:.3f} A")
    c2.metric("Zero-shot transfer", f"{TRANSFER['zero_shot_mae']:.3f} A")
    c3.metric("Running windows, physics → transfer",
              f"{TRANSFER['physics_only_running']:.2f} → {TRANSFER['zero_shot_running']:.2f} A")

    cur = pd.DataFrame(TRANSFER["curve"])
    fig = base_fig("Error on the second machine against commissioning data", "MAE (A)")
    fig.add_scatter(x=cur["days"], y=cur["scratch_mae"], name="trained from scratch",
                    mode="lines+markers", line=dict(color=GREY))
    fig.add_scatter(x=cur["days"], y=cur["transfer_finetune_mae"],
                    name="transferred, fine-tuned", mode="lines+markers",
                    line=dict(color=BLUE))
    fig.add_scatter(x=cur["days"], y=cur["transfer_linear_mae"],
                    name="transferred, linear head", mode="lines+markers",
                    line=dict(color="#9fb3c4", dash="dot"))
    fig.update_xaxes(title="days of target-machine data")
    st.plotly_chart(fig, use_container_width=True)

    tbl = cur[["days", "windows", "scratch_mae", "transfer_finetune_mae",
               "scratch_running", "transfer_finetune_running"]].copy()
    tbl.columns = ["days", "windows", "scratch MAE", "transfer MAE",
                   "scratch MAE (running)", "transfer MAE (running)"]
    st.dataframe(tbl, hide_index=True, use_container_width=True)
    st.caption("Below about three days the transferred model wins; beyond that the two "
               "converge and the advantage disappears.")

# --- report ---------------------------------------------------------------
with tabs[5]:
    st.subheader("Project report")
    for name, label in (("Minor-Project-Report.pdf", "Download the report (PDF)"),
                        ("Minor-Project-Report.docx", "Download the report (DOCX)")):
        p = ROOT / name
        if p.exists():
            st.download_button(label, p.read_bytes(), file_name=name, mime=None)
        else:
            st.write(f"{name} is not in this checkout.")

    st.subheader("Dataset")
    ds = METRICS["dataset"]
    st.write(f"**{ds['dataset']}** — {ds['source']}, licence {ds['license']}.")
    st.write(f"{ds['raw_rows']:,} samples at {ds['sample_interval_s']} s, "
             f"aggregated to {ds['windows']:,} five-minute windows.")
    st.caption(ds["citation"])

    with st.expander("Full metrics file"):
        st.json(METRICS)
