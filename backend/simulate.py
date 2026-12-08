"""
simulate.py -- physics-based data generator for the digital twin.

The twin does not only replay history: it generates sensor data from first
principles so a scenario can be run before anything is changed on the real
machine. State variables are the receiver pressure and the oil temperature; the
controller is the real three-state load / idle / stop hysteresis.

What the scenario knobs do physically
  leak_area_mm2 : orifice size of an air leak (seals, couplings, dryer valves)
  fouling       : 0..1 valve/ring wear -> lower volumetric efficiency, more friction
  ambient_c     : intake air temperature -> density and discharge temperature
  demand_m3_min : network air consumption (drives the duty cycle)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace

import numpy as np

from physics import (DEFAULT_SPEC, P_ATM, R_AIR, CompressorSpec, air_density,
                     ideal_cycle, leak_flow_kg_s, OperatingPoint,
                     oil_steady_state_c, health_adjusted_spec)

RHO_REF = air_density(P_ATM, 293.15)
LOADED, IDLE, STOPPED = 1, 0, -1


@dataclass
class SimConfig:
    days: float = 3.0
    dt_s: float = 10.0
    leak_area_mm2: float = 0.08
    fouling: float = 0.12
    ambient_c: float = 22.0
    demand_m3_min: float = 0.06
    tariff_usd_per_kwh: float = 0.16
    stop_delay_min: float = 6.0     # unloaded minutes before the motor is switched off
    seed: int = 7


def demand_profile(hour: float) -> float:
    """Metro duty pattern: quiet at night, peaks at the morning/evening rush."""
    if hour < 5.0:
        return 0.12
    if 7.0 <= hour < 9.5:
        return 1.0
    if 17.0 <= hour < 19.5:
        return 0.95
    if 9.5 <= hour < 17.0:
        return 0.6
    if 19.5 <= hour < 23.0:
        return 0.45
    return 0.25


def simulate(cfg: SimConfig, spec: CompressorSpec = DEFAULT_SPEC) -> dict:
    rng = np.random.default_rng(cfg.seed)
    dt = cfg.dt_s
    steps = int(cfg.days * 86400 / dt)

    p_res = 0.5 * (spec.load_bar_g + spec.unload_bar_g) + P_ATM    # bar(a), mid-band
    t_recv = cfg.ambient_c + 10.0 + 273.15                        # receiver air temp
    t_oil = cfg.ambient_c + 30.0
    state = IDLE
    idle_time = 0.0

    energy_kwh = 0.0
    loaded_steps = 0
    run_steps = 0
    starts = 0
    leak_loss_kg = 0.0
    rows = []

    demand_base = cfg.demand_m3_min / 60.0 * RHO_REF              # kg/s at full profile

    for k in range(steps):
        t_s = k * dt
        hour = (t_s / 3600.0) % 24.0

        # seal wear creeps up during the scenario
        fouling_now = min(0.95, cfg.fouling + 0.05 * (t_s / 86400.0) / max(cfg.days, 1e-9))
        sp = health_adjusted_spec(spec, fouling_now)

        # ---- three-state controller with real hysteresis ----
        # Load below the cut-in pressure, unload at the cut-out pressure, and stop
        # the motor only after the machine has idled long enough (the pressure can
        # only fall once unloaded, so a pure level trigger would never stop it).
        prev = state
        p_g = p_res - P_ATM
        if state == LOADED and p_g >= spec.unload_bar_g:
            state, idle_time = IDLE, 0.0
        elif state == IDLE:
            idle_time += dt
            if p_g <= spec.load_bar_g:
                state, idle_time = LOADED, 0.0
            elif idle_time >= cfg.stop_delay_min * 60.0:
                state, idle_time = STOPPED, 0.0
        elif state == STOPPED and p_g <= spec.restart_bar_g:
            state, idle_time = IDLE, 0.0
        if state == LOADED and prev != LOADED:
            starts += 1

        op = OperatingPoint(p_discharge_bar_g=max(p_g, 0.0),
                            t_inlet_c=cfg.ambient_c + 5.0, load=(state == LOADED))
        cyc = ideal_cycle(sp, op)
        if state == LOADED:
            loaded_steps += 1
        if state != STOPPED:
            run_steps += 1

        power_kw = cyc["electrical_power_kw"] if state != STOPPED else 0.03
        m_in = cyc["mass_flow_kg_s"] if state == LOADED else 0.0

        m_demand = demand_base * demand_profile(hour)
        m_leak = leak_flow_kg_s(max(p_res, P_ATM), cfg.leak_area_mm2)
        leak_loss_kg += m_leak * dt

        # ---- receiver mass balance (ideal gas) ----
        m_tank = (p_res * 1e5 * spec.receiver_m3) / (R_AIR * t_recv)
        m_tank = max(m_tank + (m_in - m_demand - m_leak) * dt, 0.0)
        p_res = (m_tank * R_AIR * t_recv) / (spec.receiver_m3 * 1e5)

        energy_kwh += power_kw * dt / 3600.0
        i_meas = cyc["motor_current_a"] if state != STOPPED else 0.04
        i_meas += rng.normal(0, 0.04)

        # ---- lumped oil thermal model (25 min time constant) ----
        q_gen = 0.42 * power_kw + 0.30 * (1.0 if state == LOADED else 0.2)
        t_oil += (oil_steady_state_c(q_gen, cfg.ambient_c) - t_oil) * dt / 1500.0
        t_oil += rng.normal(0, 0.008)

        rows.append((t_s, max(p_g, 0.0) if state == LOADED else 0.0, p_res - P_ATM,
                     t_oil, max(i_meas, 0.02), power_kw, 1.0 if state != LOADED else 0.0,
                     1.0 if state == LOADED else 0.0))

    arr = np.array(rows)
    stride = max(int(60 / dt), 1)
    a = arr[::stride]

    hours = cfg.days * 24.0
    duty = 100.0 * loaded_steps / max(steps, 1)
    run_pct = 100.0 * run_steps / max(steps, 1)
    leak_m3 = leak_loss_kg / RHO_REF
    cap = max(spec.design_fad_m3_min, 1e-6)
    leak_energy = energy_kwh * min(1.0, (leak_m3 / (cfg.days * 24 * 60)) / cap)

    leak_penalty = min(38.0, cfg.leak_area_mm2 * 9.0)
    health = float(np.clip(100.0 - leak_penalty - 32.0 * cfg.fouling, 5.0, 100.0))

    series = [{
        "t_hours": round(float(r[0]) / 3600.0, 3),
        "discharge_bar_g": round(float(r[1]), 3),
        "receiver_bar_g": round(float(max(r[2], 0.0)), 3),
        "oil_c": round(float(r[3]), 2),
        "current_a": round(float(r[4]), 3),
        "power_kw": round(float(r[5]), 3),
        "running": bool(r[7] > 0.5),
    } for r in a]

    loaded_rows = a[a[:, 7] > 0.5]
    return {
        "config": asdict(cfg),
        "summary": {
            "hours_simulated": round(hours, 2),
            "samples": len(series),
            "energy_kwh": round(energy_kwh, 2),
            "cost_usd": round(energy_kwh * cfg.tariff_usd_per_kwh, 2),
            "average_kw": round(energy_kwh / max(hours, 1e-9), 3),
            "duty_cycle_pct": round(duty, 1),
            "running_pct": round(run_pct, 1),
            "cycles": int(starts),
            "cycles_per_day": round(starts / max(cfg.days, 1e-9), 1),
            "mean_oil_c": round(float(np.mean(a[:, 3])), 2),
            "max_oil_c": round(float(np.max(a[:, 3])), 2),
            "mean_discharge_bar_g": round(float(np.mean(loaded_rows[:, 1])) if len(loaded_rows) else 0.0, 2),
            "leak_loss_m3": round(leak_m3, 2),
            "leak_cost_usd": round(leak_energy * cfg.tariff_usd_per_kwh, 2),
            "health_index": round(health, 1),
            "fouling": round(cfg.fouling, 3),
            "leak_area_mm2": cfg.leak_area_mm2,
        },
        "series": series,
    }


def compare_scenarios(base: SimConfig) -> dict:
    """Healthy vs. leaking twin, for the what-if panel."""
    healthy = simulate(replace(base, leak_area_mm2=0.0, fouling=0.02, seed=base.seed))
    leaking = simulate(replace(base, leak_area_mm2=1.4, fouling=0.35, seed=base.seed))
    dh = leaking["summary"]["energy_kwh"] - healthy["summary"]["energy_kwh"]
    return {
        "healthy": healthy["summary"],
        "leaking": leaking["summary"],
        "delta": {
            "extra_kwh": round(dh, 2),
            "extra_cost_usd": round(dh * base.tariff_usd_per_kwh, 2),
            "extra_cost_pct": round(100.0 * dh / max(healthy["summary"]["energy_kwh"], 1e-9), 1),
            "duty_cycle_delta_pct": round(leaking["summary"]["duty_cycle_pct"]
                                          - healthy["summary"]["duty_cycle_pct"], 1),
        },
    }


if __name__ == "__main__":
    r = simulate(SimConfig(days=3))
    print(r["summary"])
    print("first point:", r["series"][0])
    print(compare_scenarios(SimConfig(days=2))["delta"])
