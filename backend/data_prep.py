"""
data_prep.py -- turn the raw 1.5 M-row MetroPT-3 log into analysis windows.

Source: MetroPT-3 Dataset, UCI ML Repository id 791 (CC BY 4.0)
Davari, Veloso, Ribeiro & Gama (2021), "Predictive maintenance based on anomaly
detection using deep learning for air production unit in the railway industry".

The raw log is sampled every ~10 s from Feb to Sep 2020 by an onboard device on a
metro train's air production unit (a reciprocating compressor + dryer + receiver).
It ships with company maintenance reports (four air-leak events), which we keep
as ground truth labels for the maintenance model.

Outputs
  data/windows_5min.csv   one row per 5-minute window, engineering features
  data/failures.csv       reported failure events (labels)
  data/provenance.json    dataset citation + derived statistics
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "rawdata" / "MetroPT3(AirCompressor).csv"
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)

# Company failure reports shipped with the dataset (local time, Europe/Lisbon).
FAILURES = [
    {"id": 1, "start": "2020-04-18 00:00", "end": "2020-04-18 23:59",
     "type": "Air leak", "severity": "High stress", "maintenance": None},
    {"id": 2, "start": "2020-05-29 23:30", "end": "2020-05-30 06:00",
     "type": "Air leak", "severity": "High stress", "maintenance": "2020-05-30 12:00"},
    {"id": 3, "start": "2020-06-05 10:00", "end": "2020-06-07 14:30",
     "type": "Air leak", "severity": "High stress", "maintenance": "2020-06-08 16:00"},
    {"id": 4, "start": "2020-07-15 14:30", "end": "2020-07-15 19:00",
     "type": "Air leak", "severity": "High stress", "maintenance": "2020-07-16 00:00"},
]

COLS = ["TP2", "TP3", "H1", "DV_pressure", "Reservoirs", "Oil_temperature",
        "Motor_current", "COMP", "DV_eletric", "Towers", "MPG", "LPS",
        "Pressure_switch", "Oil_level", "Caudal_impulses"]


def ambient_c(ts: pd.Series) -> pd.Series:
    """
    Seasonal ambient temperature model for the operating site (Porto, PT).
    The dataset logs no ambient sensor, so the twin carries a documented
    meteorological estimate: ~12 C in February rising to ~21 C in July.
    """
    doy = ts.dt.day_of_year.astype(float)
    return 16.5 - 4.9 * np.cos(2 * np.pi * (doy - 20) / 365.25)


def build_windows(step: str = "5min") -> pd.DataFrame:
    df = pd.read_csv(RAW, usecols=["timestamp"] + COLS, parse_dates=["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    df["loaded"] = (df["DV_eletric"] > 0.5).astype("int8")
    df["running"] = (df["Motor_current"] > 0.8).astype("int8")
    df["mode_change"] = df["loaded"].diff().abs().fillna(0).astype("int8")

    g = df.set_index("timestamp")
    w = g.resample(step).agg(
        n=("Motor_current", "size"),
        load_frac=("loaded", "mean"),
        run_frac=("running", "mean"),
        i_mean=("Motor_current", "mean"),
        i_std=("Motor_current", "std"),
        i_max=("Motor_current", "max"),
        oil_t=("Oil_temperature", "mean"),
        oil_max=("Oil_temperature", "max"),
        oil_min=("Oil_temperature", "min"),
        tp2=("TP2", "mean"),
        tp2_max=("TP2", "max"),
        tp3=("TP3", "mean"),
        tp3_min=("TP3", "min"),
        h1=("H1", "mean"),
        dv_pressure=("DV_pressure", "mean"),
        reservoirs=("Reservoirs", "mean"),
        reservoirs_min=("Reservoirs", "min"),
        impulses=("Caudal_impulses", "sum"),
        mode_changes=("mode_change", "sum"),
        mpg=("MPG", "mean"),
        lps=("LPS", "mean"),
        oil_level_alarm=("Oil_level", "mean"),
        pressure_switch=("Pressure_switch", "mean"),
    )
    w = w.dropna(subset=["i_mean"]).reset_index()

    secs = pd.Timedelta(step).total_seconds()
    w["ambient_c"] = ambient_c(w["timestamp"])
    # Compressor discharge pressure is only developed while the machine is loaded;
    # the steady value is the window max, not the mean (which mixes in unloaded samples).
    w["p_discharge_bar_g"] = np.where(w["load_frac"] > 0.25, w["tp2_max"], np.nan)
    w["p_discharge_bar_g"] = w["p_discharge_bar_g"].ffill().bfill()
    w["p_discharge_bar_g"] = w["p_discharge_bar_g"].fillna(w["reservoirs"]).clip(6.0, 12.0)
    w["cycles_per_hour"] = np.where(w["load_frac"] > 0, w["mode_changes"] / 2.0 * 3600.0 / secs, 0.0)
    w["loaded_seconds"] = w["load_frac"] * secs
    w["air_pulses_per_min"] = w["impulses"] / (secs / 60.0)

    # ---- air-leak signature: pressure decay while the compressor is unloaded ----
    # 15-minute centred slope of receiver pressure during unloaded stretches.
    dt_min = pd.Timedelta(step).total_seconds() / 60.0
    res = w["reservoirs"]
    slope = (res.shift(-1) - res.shift(1)) / (2 * dt_min)
    idle = (w["load_frac"] < 0.15) & (w["run_frac"] > 0.5)
    w["decay_bar_per_min"] = np.where(idle, (-slope).clip(lower=0), np.nan)
    w["decay_bar_per_min"] = (w["decay_bar_per_min"]
                              .interpolate(limit=6).fillna(0.0)
                              .rolling(3, min_periods=1).mean())
    w["duty_cycle_24h"] = w["load_frac"].rolling(288, min_periods=24).mean()
    w["oil_t_24h"] = w["oil_t"].rolling(288, min_periods=24).mean()

    # average compression ratio relative to ambient suction
    from physics import P_ATM  # local import keeps this script runnable standalone
    w["pressure_ratio"] = (w["p_discharge_bar_g"] + P_ATM) / (P_ATM + 0.02)

    # ---- labels -------------------------------------------------------------
    w["fault"] = 0
    for f in FAILURES:
        m = (w["timestamp"] >= f["start"]) & (w["timestamp"] <= f["end"])
        w.loc[m, "fault"] = 1
        f["windows"] = int(m.sum())
    return w


def main() -> None:
    w = build_windows()
    keep = ["timestamp", "n", "load_frac", "run_frac", "i_mean", "i_std", "i_max",
            "oil_t", "oil_max", "oil_min", "tp2", "tp2_max", "tp3", "tp3_min", "h1",
            "dv_pressure", "reservoirs", "reservoirs_min", "impulses", "mode_changes",
            "mpg", "lps", "oil_level_alarm", "pressure_switch", "ambient_c",
            "p_discharge_bar_g", "cycles_per_hour", "loaded_seconds",
            "air_pulses_per_min", "decay_bar_per_min", "duty_cycle_24h", "oil_t_24h",
            "pressure_ratio", "fault"]
    w[keep].to_csv(OUT / "windows_5min.csv", index=False)

    pd.DataFrame(FAILURES).to_csv(OUT / "failures.csv", index=False)

    provenance = {
        "dataset": "MetroPT-3 (Air Production Unit of a metro train)",
        "source": "UCI Machine Learning Repository, id 791",
        "url": "https://archive.ics.uci.edu/dataset/791/metropt+3+dataset",
        "mirror": "https://www.kaggle.com/datasets/joebeachcapital/metropt-3-dataset",
        "license": "CC BY 4.0",
        "citation": ("Davari, N., Veloso, B., Ribeiro, R.P., Pereira, P.M., Gama, J. (2021) "
                     "Predictive maintenance based on anomaly detection using deep learning "
                     "for air production unit in the railway industry. IEEE DSAA."),
        "machine": "motor-driven single-stage reciprocating compressor, 400 V 3-phase",
        "raw_rows": 1516948,
        "raw_span": ["2020-02-01 00:00:00", "2020-09-01 03:59:50"],
        "sample_interval_s": 10,
        "windows": int(len(w)),
        "window_minutes": 5,
        "failures": FAILURES,
        "assumptions": [
            "ambient temperature reconstructed from a seasonal model (no sensor in dataset)",
            "suction drawn at ambient pressure, ~1.01 bar(a)",
            "motor voltage 400 V, power factor 0.86 (nameplate, not logged)",
        ],
    }
    (OUT / "provenance.json").write_text(json.dumps(provenance, indent=2))
    print(f"wrote {len(w)} windows -> {OUT/'windows_5min.csv'}")
    print(w[["load_frac", "i_mean", "oil_t", "p_discharge_bar_g", "decay_bar_per_min"]]
          .describe().round(3).to_string())


if __name__ == "__main__":
    main()
