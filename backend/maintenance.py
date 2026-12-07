"""
maintenance.py -- when should the next service be?

The recommendation is not a fixed calendar interval: it comes from the twin's
health trajectory. Current health, its 14-day degradation slope and the wear
rates of each subsystem are projected forward until they cross the service
threshold, and the result is compared with the OEM interval and health-based
risk band. Whichever comes first wins.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SERVICE_THRESHOLD = 60.0
CRITICAL_THRESHOLD = 40.0
OEM_INTERVAL_DAYS = 90.0

COMPONENTS = [
    ("leak", "Air-tightness / leaks", "health_leak",
     "Ultrasonic leak survey: couplings, hose clamps, dryer valve seats"),
    ("duty", "Duty cycle / load", "health_duty",
     "Verify unload setpoints and receiver sizing; a rising duty cycle means air is lost"),
    ("thermal", "Thermal / oil", "health_thermal",
     "Clean the oil cooler and check oil level, viscosity and separator differential"),
    ("elec", "Electrical / valves", "health_elec",
     "Inspect valve plates, piston rings and motor current signature"),
]


def _daily(h: pd.DataFrame, col: str) -> pd.Series:
    return h.set_index("timestamp")[col].resample("D").mean()


def _slope_per_day(s: pd.Series) -> float:
    s = s.dropna()
    if len(s) < 5:
        return 0.0
    x = np.arange(len(s), dtype=float)
    return float(np.polyfit(x, s.to_numpy(), 1)[0])


def schedule(h: pd.DataFrame, metrics: dict, last_maintenance: str | None = None) -> dict:
    now = h["timestamp"].max()
    tail24 = h[h["timestamp"] > now - pd.Timedelta(hours=24)]
    tail7 = h[h["timestamp"] > now - pd.Timedelta(days=7)]

    health_now = float(tail7["health"].mean())
    health_24h = float(tail24["health"].mean())

    daily = _daily(h.tail(60 * 288), "health")
    slope = _slope_per_day(daily)                    # health points per day
    # degradation is negative health per day
    deg_per_day = max(-slope, 0.0)

    def days_to(threshold: float) -> float | None:
        if health_now <= threshold:
            return 0.0
        if deg_per_day <= 1e-4:
            return None
        return float((health_now - threshold) / deg_per_day)

    d_service = days_to(SERVICE_THRESHOLD)
    d_critical = days_to(CRITICAL_THRESHOLD)

    if health_now >= 75:
        risk, label = "low", "Healthy"
    elif health_now >= SERVICE_THRESHOLD:
        risk, label = "medium", "Monitor"
    elif health_now >= CRITICAL_THRESHOLD:
        risk, label = "high", "Service due"
    else:
        risk, label = "critical", "Intervene now"

    # OEM calendar limit (measured from the last recorded intervention)
    last_maint = pd.Timestamp(last_maintenance) if last_maintenance else None
    oem_days = OEM_INTERVAL_DAYS
    if last_maint is not None:
        oem_days = max(OEM_INTERVAL_DAYS - (now - last_maint).total_seconds() / 86400.0, 0.0)

    candidates = [x for x in (d_service, oem_days) if x is not None]
    plan_days = float(np.floor(min(candidates))) if candidates else None
    plan_days = max(0.0, min(plan_days, 365.0)) if plan_days is not None else None
    planned_date = (now + pd.Timedelta(days=plan_days)) if plan_days is not None else None

    if health_now <= SERVICE_THRESHOLD:
        plan_reason = "threshold"
    elif d_service is not None and d_service <= oem_days:
        plan_reason = "degradation"
    else:
        plan_reason = "oem_interval"

    # expected remaining useful life: time until the critical threshold
    rul_days = d_critical if d_critical is not None else None

    comps = []
    for key, name, col, action in COMPONENTS:
        score = float(tail24[col].mean())
        trend = _slope_per_day(_daily(h.tail(30 * 288), col))
        comps.append({
            "key": key, "name": name, "score": round(score, 1),
            "trend_per_day": round(trend, 2),
            "state": "ok" if score >= 75 else "watch" if score >= SERVICE_THRESHOLD
                     else "attention" if score >= CRITICAL_THRESHOLD else "replace",
            "action": action,
        })

    # 30-day projection of the health index for the chart
    days = np.arange(0, 31)
    proj = np.clip(health_now + slope * days, 2.0, 100.0)
    projection = [{"day": int(d), "date": str((now + pd.Timedelta(days=int(d))).date()),
                   "health": round(float(v), 1),
                   "threshold": SERVICE_THRESHOLD} for d, v in zip(days, proj)]

    reasons = []
    if deg_per_day > 0.05:
        reasons.append(f"Health index is falling {-slope:.2f} points/day over the last 60 days.")
    leak_score = tail24["health_leak"].mean()
    if leak_score < 75:
        reasons.append("Receiver pressure decays faster than the healthy baseline: air is being lost.")
    if tail24["health_duty"].mean() < 75:
        reasons.append("Loaded fraction is above the commissioning baseline, consistent with leakage.")
    if tail24["health_thermal"].mean() < 75:
        reasons.append("Oil temperature runs hotter than the physics model predicts for this load.")
    if not reasons:
        reasons.append("All subsystems are inside their normal band.")

    return {
        "as_of": str(now),
        "health": round(health_now, 1),
        "health_24h": round(health_24h, 1),
        "trend_per_day": round(slope, 3),
        "risk": risk,
        "label": label,
        "days_to_service": None if d_service is None else round(d_service, 1),
        "days_to_critical": None if d_critical is None else round(d_critical, 1),
        "oem_days_remaining": round(oem_days, 1),
        "planned_days": plan_days,
        "planned_date": str(planned_date.date()) if planned_date is not None else None,
        "plan_reason": plan_reason,
        "rul_days": None if rul_days is None else round(min(rul_days, 365.0), 1),
        "components": comps,
        "reasons": reasons,
        "projection": projection,
        "last_maintenance": str(last_maint) if last_maint is not None else None,
        "failure_validation": metrics["health"]["failure_detection"],
        "thresholds": {"service": SERVICE_THRESHOLD, "critical": CRITICAL_THRESHOLD,
                       "oem_interval_days": OEM_INTERVAL_DAYS},
    }
