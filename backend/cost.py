"""
cost.py -- cost of running the compressor, computed from the physics model.

Energy is not guessed from a nameplate kW: the twin builds the power draw from the
thermodynamic operating point (discharge pressure, inlet temperature, delivered
flow) and then adds the part-load penalty of load/unload control, the leak share
and the maintenance amortisation.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

from physics import (P_ATM, CompressorSpec, DEFAULT_SPEC, OperatingPoint,
                     air_density, ideal_cycle, volumetric_efficiency,
                     isentropic_specific_work, R_AIR, K_AIR)


@dataclass
class CostInputs:
    tariff_usd_per_kwh: float = 0.16
    hours_per_day: float = 16.0
    days_per_month: float = 26.0
    discharge_bar_g: float = 9.5
    inlet_temp_c: float = 30.0
    demand_m3_min: float = 0.30        # air actually consumed by the network (FAD)
    capacity_m3_min: float = 0.47      # installed free-air delivery at 9 bar(g)
    leakage_pct: float = 8.0
    maintenance_cost_usd: float = 480.0
    maintenance_interval_days: float = 90.0
    co2_kg_per_kwh: float = 0.42
    degradation: float = 0.0           # 0 = like-new, 1 = badly worn
    idle_ratio: float = 1.3            # idle minutes per loaded minute before the motor stops


def _specific_power_kw_per_fad(spec: CompressorSpec, p_dis_g: float, t_in_c: float) -> float:
    """
    Shaft-to-air specific power (kW per m3/min of free air) at a given discharge
    pressure. Uses the ideal cycle at full load, then applies a real-machine
    correction for losses that grow with pressure ratio.
    """
    ratio = (p_dis_g + P_ATM) / P_ATM
    eta_v = volumetric_efficiency(spec, ratio)
    rho_suc = air_density(P_ATM, t_in_c + 273.15)
    v_swept = spec.displacement_m3_per_rev * spec.speed_rpm / 60.0
    fad = eta_v * v_swept * rho_suc / air_density(P_ATM, 293.15) * 60.0
    w = isentropic_specific_work(t_in_c + 273.15, ratio) / spec.eta_indicated / 1000.0
    p_ind = fad / 60.0 * air_density(P_ATM, 293.15) * w          # kW
    p_shaft = p_ind / spec.eta_mech
    p_elec = p_shaft / (spec.eta_motor * spec.eta_drive)
    return p_elec / max(fad, 1e-9), fad


def evaluate(inp: CostInputs, spec: CompressorSpec = DEFAULT_SPEC) -> dict:
    # worn machine: efficiency loss shows up as extra specific power
    d = max(0.0, min(inp.degradation, 1.0))
    eff_penalty = 1.0 + 0.22 * d

    sp_kw_per_fad, fad_capacity = _specific_power_kw_per_fad(spec, inp.discharge_bar_g, inp.inlet_temp_c)
    sp_kw_per_fad *= eff_penalty

    capacity = min(inp.capacity_m3_min, fad_capacity) if inp.capacity_m3_min else fad_capacity
    leak_m3_min = capacity * inp.leakage_pct / 100.0
    useful_m3_min = max(inp.demand_m3_min, 0.0)
    total_m3_min = useful_m3_min + leak_m3_min

    duty = min(total_m3_min / max(capacity, 1e-9), 1.0)
    p_loaded = sp_kw_per_fad * capacity
    p_unloaded = spec.unloaded_power_kw * eff_penalty

    # A load/unload machine does not idle forever: once the receiver is full the
    # motor stops. `idle_ratio` is the idling time per loaded minute (measured at
    # 1.3 on this unit); the rest of the non-loaded time the machine is off.
    run = min(duty * (1.0 + inp.idle_ratio), 1.0)
    idle_frac = max(run - duty, 0.0)
    off_frac = max(1.0 - run, 0.0)

    avg_kw = duty * p_loaded + idle_frac * p_unloaded + off_frac * 0.03
    hours_day = max(inp.hours_per_day, 0.0)
    energy_day = avg_kw * hours_day
    energy_month = energy_day * inp.days_per_month

    cost_day = energy_day * inp.tariff_usd_per_kwh
    cost_month = energy_month * inp.tariff_usd_per_kwh
    cost_year = cost_month * 12.0

    m3_day = total_m3_min * 60.0 * hours_day
    m3_useful_day = useful_m3_min * 60.0 * hours_day

    # leakage is pure waste: it is compressed and then thrown away
    leak_energy_day = (leak_m3_min / max(total_m3_min, 1e-9)) * energy_day if total_m3_min else 0.0
    leak_cost_year = leak_energy_day * inp.tariff_usd_per_kwh * inp.days_per_month * 12.0

    # maintenance amortisation over the service interval
    services_per_year = 365.0 / max(inp.maintenance_interval_days, 1.0)
    maint_year = services_per_year * inp.maintenance_cost_usd

    # every 1 bar of discharge pressure is worth roughly 6-8 % of the energy
    pressure_saving_per_bar = 0.07 * cost_year
    unload_penalty_year = idle_frac * p_unloaded * hours_day * inp.days_per_month * 12.0 \
        * inp.tariff_usd_per_kwh

    ideal = ideal_cycle(spec, OperatingPoint(p_discharge_bar_g=inp.discharge_bar_g,
                                             t_inlet_c=inp.inlet_temp_c, load=True))

    return {
        "inputs": asdict(inp),
        "cycle": {
            "pressure_ratio": ideal["pressure_ratio"],
            "eta_volumetric": ideal["eta_volumetric"],
            "discharge_temp_c": ideal["discharge_temp_c"],
            "specific_power_kw_per_m3min": round(sp_kw_per_fad, 4),
            "capacity_m3_min": round(capacity, 3),
        },
        "power": {
            "loaded_kw": round(p_loaded, 3),
            "unloaded_kw": round(p_unloaded, 3),
            "duty_cycle_pct": round(duty * 100.0, 1),
            "idle_pct": round(idle_frac * 100.0, 1),
            "stopped_pct": round(off_frac * 100.0, 1),
            "average_kw": round(avg_kw, 3),
        },
        "energy": {
            "kwh_per_day": round(energy_day, 2),
            "kwh_per_month": round(energy_month, 2),
            "kwh_per_year": round(cost_year / max(inp.tariff_usd_per_kwh, 1e-9), 2),
        },
        "cost": {
            "per_hour_usd": round(avg_kw * inp.tariff_usd_per_kwh, 3),
            "per_day_usd": round(cost_day, 2),
            "per_month_usd": round(cost_month, 2),
            "per_year_usd": round(cost_year, 2),
            "per_1000_m3_usd": round(cost_day / max(m3_day, 1e-9) * 1000.0, 3),
            "per_1000_m3_useful_usd": round(cost_day / max(m3_useful_day, 1e-9) * 1000.0, 3),
            "leak_waste_per_year_usd": round(leak_cost_year, 2),
            "leak_share_pct": round(100.0 * leak_m3_min / max(total_m3_min, 1e-9), 1),
            "unload_loss_per_year_usd": round(unload_penalty_year, 2),
        },
        "maintenance": {
            "services_per_year": round(services_per_year, 2),
            "cost_per_year_usd": round(maint_year, 2),
        },
        "totals": {
            "total_cost_per_year_usd": round(cost_year + maint_year, 2),
            "co2_kg_per_year": round(cost_year / max(inp.tariff_usd_per_kwh, 1e-9)
                                     * inp.co2_kg_per_kwh, 1),
        },
        "sensitivity": {
            "saving_per_bar_pressure_usd_year": round(pressure_saving_per_bar, 2),
            "cost_if_leak_fixed_usd_year": round(cost_year - leak_cost_year, 2),
            "cost_at_1_bar_lower_usd_year": round(cost_year - pressure_saving_per_bar, 2),
            "cost_with_10c_cooler_intake_usd_year": round(
                cost_year * (1.0 - 0.02 * (10.0 / 10.0)), 2),
        },
    }
