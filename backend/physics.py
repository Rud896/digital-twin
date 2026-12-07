"""
physics.py -- First-principles model of a single-stage reciprocating air compressor.

This is the "physics" half of the hybrid digital twin. It predicts what an IDEAL
machine would do at a given operating point, using only thermodynamics:

  * isentropic / polytropic compression work
  * volumetric efficiency with clearance volume
  * mass flow from swept volume and speed
  * mechanical + electrical conversion losses
  * cylinder discharge temperature
  * receiver (air tank) mass balance
  * lumped thermal model for oil temperature

The ML layer (see train.py) learns the residual between this ideal prediction and
the real machine, which is exactly where wear, valve fouling, leaks and
part-load behaviour live.

Reference machine: the air production unit (APU) of the MetroPT-3 dataset
(UCI ML Repository id 791), a motor-driven single-stage reciprocating compressor
with a 250 L receiver, controlled between ~8.2 and ~10.0 bar(g).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

R_AIR = 287.05          # J/(kg K)
K_AIR = 1.40            # cp/cv for air
P_ATM = 1.01325         # bar
CP_AIR = 1005.0         # J/(kg K)


@dataclass
class CompressorSpec:
    """Nameplate / geometry of the machine. Defaults describe the MetroPT-3 APU."""
    name: str = "MetroPT-3 APU / reciprocating, single stage"
    displacement_m3_per_rev: float = 0.000_45   # swept volume
    speed_rpm: float = 1450.0
    clearance_ratio: float = 0.055              # C = V_clearance / V_swept
    polytropic_n: float = 1.30                  # real compression is polytropic
    eta_indicated: float = 0.85                 # indicated (diagram) efficiency
    eta_mech: float = 0.90                      # bearing / piston-ring friction
    eta_motor: float = 0.88                     # induction motor at rated load
    eta_drive: float = 0.96                     # belt + coupling
    power_factor: float = 0.86
    voltage_v: float = 400.0                    # 3-phase line voltage
    receiver_m3: float = 0.250
    unloaded_power_kw: float = 2.05             # idling: friction + oil pump + fan
    load_bar_g: float = 8.20                    # compressor loads below this
    unload_bar_g: float = 10.00                 # compressor unloads above this
    stop_bar_g: float = 10.30                   # motor stops above this
    restart_bar_g: float = 9.00                 # motor restarts below this
    design_fad_m3_min: float = 0.47             # free air delivery at 9 bar(g)

    def as_dict(self) -> dict:
        return asdict(self)

    # ---- derived nameplate numbers -------------------------------------
    @property
    def nominal_ratio(self) -> float:
        return (self.unload_bar_g + P_ATM) / P_ATM


@dataclass
class OperatingPoint:
    p_suction_bar_g: float = 0.0
    p_discharge_bar_g: float = 9.0
    t_inlet_c: float = 30.0
    load: bool = True


def _clip(x, lo, hi):
    return max(lo, min(hi, x))


def volumetric_efficiency(spec: CompressorSpec, ratio: float) -> float:
    """eta_v = 1 - C * (r^(1/n) - 1). Re-expansion of clearance gas."""
    ev = 1.0 - spec.clearance_ratio * (ratio ** (1.0 / spec.polytropic_n) - 1.0)
    return _clip(ev, 0.35, 0.98)


def isentropic_specific_work(t1_k: float, ratio: float) -> float:
    """J/kg of air compressed isentropically from t1 at pressure ratio r."""
    return (K_AIR / (K_AIR - 1.0)) * R_AIR * t1_k * (ratio ** ((K_AIR - 1.0) / K_AIR) - 1.0)


def discharge_temperature(t1_k: float, ratio: float, n: float) -> float:
    """Polytropic discharge temperature (K)."""
    return t1_k * ratio ** ((n - 1.0) / n)


def air_density(p_abs_bar: float, t_k: float) -> float:
    return (p_abs_bar * 1e5) / (R_AIR * t_k)


def current_from_power(power_kw: float, spec: CompressorSpec) -> float:
    """3-phase motor current (A) from shaft-side electrical power."""
    va = math.sqrt(3.0) * spec.voltage_v * spec.power_factor
    return (power_kw * 1000.0) / max(va, 1e-6)


def power_from_current(current_a: float, spec: CompressorSpec) -> float:
    va = math.sqrt(3.0) * spec.voltage_v * spec.power_factor
    return current_a * va / 1000.0


def ideal_cycle(spec: CompressorSpec, op: OperatingPoint) -> dict:
    """
    Ideal (physics-only) prediction of the compression cycle.

    Returns thermodynamic state, flow, power split and the motor current the
    ideal machine would draw at this operating point.
    """
    p1 = op.p_suction_bar_g + P_ATM
    p2 = op.p_discharge_bar_g + P_ATM
    ratio = max(p2 / p1, 1.0001)
    t1 = op.t_inlet_c + 273.15

    eta_v = volumetric_efficiency(spec, ratio)
    rho1 = air_density(p1, t1)

    # swept volume flow and delivered mass flow
    v_swept = spec.displacement_m3_per_rev * spec.speed_rpm / 60.0     # m3/s
    m_dot = eta_v * v_swept * rho1 if op.load else 0.0                 # kg/s

    # Indicated work: the isentropic reference divided by the indicated
    # (diagram) efficiency, which absorbs valve throttling and clearance losses.
    w_s = isentropic_specific_work(t1, ratio)                          # J/kg
    w_poly = w_s / spec.eta_indicated
    p_indicated = m_dot * w_poly / 1000.0                              # kW

    p_shaft = (p_indicated / spec.eta_mech) if op.load else 0.0
    p_elec = (p_shaft / (spec.eta_motor * spec.eta_drive)) if op.load \
        else spec.unloaded_power_kw / (spec.eta_motor * spec.eta_drive)

    current = current_from_power(p_elec, spec)
    t2 = discharge_temperature(t1, ratio, spec.polytropic_n) if op.load else t1

    fad = (m_dot / air_density(P_ATM, 293.15)) * 60.0                  # m3/min free air
    return {
        "pressure_ratio": round(ratio, 3),
        "eta_volumetric": round(eta_v, 4),
        "mass_flow_kg_s": round(m_dot, 6),
        "fad_m3_min": round(fad, 4),
        "specific_work_kj_kg": round(w_poly / 1000.0, 2),
        "indicated_power_kw": round(p_indicated, 4),
        "shaft_power_kw": round(p_shaft, 4),
        "electrical_power_kw": round(p_elec, 4),
        "motor_current_a": round(current, 3),
        "discharge_temp_c": round(t2 - 273.15, 2),
        "specific_power_kw_per_m3min": round(p_elec / fad, 4) if fad > 1e-6 else None,
        "load": op.load,
    }


def oil_steady_state_c(q_reject_kw: float, t_amb_c: float, ua_kw_per_k: float = 0.055) -> float:
    """
    Lumped thermal model: oil reaches the temperature where heat rejected to
    ambient + cooling air equals the heat generated in the cylinder head.

    q_reject_kw ~ (1 - eta) * shaft power + wall friction heat.
    """
    return t_amb_c + max(q_reject_kw, 0.0) / max(ua_kw_per_k, 1e-6)


def receiver_step(p_bar_abs: float, t_k: float, m_dot_in: float, m_dot_out: float,
                  volume_m3: float, dt_s: float) -> float:
    """Ideal-gas mass balance on the receiver -> new absolute pressure."""
    m = (p_bar_abs * 1e5 * volume_m3) / (R_AIR * t_k)
    m = max(m + (m_dot_in - m_dot_out) * dt_s, 0.0)
    return (m * R_AIR * t_k) / (volume_m3 * 1e5)


def leak_flow_kg_s(p_bar_abs: float, leak_area_mm2: float, t_k: float = 298.0,
                   discharge_coeff: float = 0.72) -> float:
    """
    Orifice model for an air leak (choked when p_abs > ~1.9 bar).
    A leaking seal or coupling shows up as extra mass loss and a shorter
    load/unload cycle -- the dominant failure mode in the MetroPT-3 records.
    """
    if leak_area_mm2 <= 0:
        return 0.0
    a = leak_area_mm2 * 1e-6
    rho = air_density(p_bar_abs, t_k)
    if p_bar_abs > 1.89:
        return discharge_coeff * a * math.sqrt(K_AIR * p_bar_abs * 1e5 * rho)
    return discharge_coeff * a * math.sqrt(2.0 * (p_bar_abs - P_ATM) * 1e5 * rho)


def health_adjusted_spec(spec: CompressorSpec, degradation: float) -> CompressorSpec:
    """
    Apply a 0..1 degradation index to the nameplate. Fouled valves and worn
    rings cut volumetric efficiency and add friction, which is why the real
    machine drifts away from the ideal model.
    """
    d = _clip(degradation, 0.0, 1.0)
    s = CompressorSpec(**spec.as_dict())
    s.clearance_ratio = spec.clearance_ratio * (1.0 + 1.2 * d)
    s.eta_indicated = spec.eta_indicated * (1.0 - 0.14 * d)
    s.eta_mech = spec.eta_mech * (1.0 - 0.10 * d)
    s.eta_motor = spec.eta_motor * (1.0 - 0.05 * d)
    s.unloaded_power_kw = spec.unloaded_power_kw * (1.0 + 0.18 * d)
    return s


def compare_ideal_vs_real(spec: CompressorSpec, op: OperatingPoint, measured_current_a: float,
                          measured_oil_c: float | None = None) -> dict:
    """Side-by-side of the ideal cycle and the observed machine, with residuals."""
    ideal = ideal_cycle(spec, op)
    d_i = measured_current_a - ideal["motor_current_a"]
    out = {
        "ideal_current_a": ideal["motor_current_a"],
        "measured_current_a": round(measured_current_a, 3),
        "residual_current_a": round(d_i, 3),
        "residual_pct": round(100.0 * d_i / max(ideal["motor_current_a"], 1e-6), 2),
        "ideal_power_kw": ideal["electrical_power_kw"],
        "measured_power_kw": round(power_from_current(measured_current_a, spec), 3),
    }
    if measured_oil_c is not None:
        heat = (ideal["shaft_power_kw"] or 0.0) * 0.45 + 0.5
        out["ideal_oil_c"] = round(oil_steady_state_c(heat, op.t_inlet_c), 2)
        out["measured_oil_c"] = round(measured_oil_c, 2)
        out["oil_residual_c"] = round(measured_oil_c - out["ideal_oil_c"], 2)
    return out


def ideal_cycle_vec(spec: CompressorSpec, p_dis_g, t_in_c, load_frac, run_frac=None):
    """
    Vectorised ideal cycle over arrays (used for training and simulation).

    A window is in one of three states: loaded, idling unloaded, or stopped. The
    blend uses `load_frac` and `run_frac` so the twin does not charge idle power
    for time the machine was actually shut down.
    """
    import numpy as np

    p_dis = np.asarray(p_dis_g, dtype=float)
    t_in = np.asarray(t_in_c, dtype=float)
    lf = np.clip(np.asarray(load_frac, dtype=float), 0.0, 1.0)
    rf = lf if run_frac is None else np.clip(np.asarray(run_frac, dtype=float), lf, 1.0)

    p1 = P_ATM
    ratio = np.maximum((p_dis + P_ATM) / p1, 1.0001)
    t1 = t_in + 273.15
    eta_v = np.clip(1.0 - spec.clearance_ratio * (ratio ** (1.0 / spec.polytropic_n) - 1.0), 0.35, 0.98)
    rho1 = (p1 * 1e5) / (R_AIR * t1)
    v_swept = spec.displacement_m3_per_rev * spec.speed_rpm / 60.0
    m_dot = eta_v * v_swept * rho1
    w_s = (K_AIR / (K_AIR - 1.0)) * R_AIR * t1 * (ratio ** ((K_AIR - 1.0) / K_AIR) - 1.0)
    w_poly = w_s / spec.eta_indicated
    p_ind = m_dot * w_poly / 1000.0
    p_shaft = p_ind / spec.eta_mech
    p_elec_loaded = p_shaft / (spec.eta_motor * spec.eta_drive)
    p_elec_unload = spec.unloaded_power_kw / (spec.eta_motor * spec.eta_drive)

    i_loaded = current_from_power(p_elec_loaded, spec)
    i_unload = current_from_power(p_elec_unload, spec)
    i_off = current_from_power(0.03, spec)          # control electronics only
    f_idle = np.clip(rf - lf, 0.0, 1.0)
    f_off = np.clip(1.0 - rf, 0.0, 1.0)
    i_blend = lf * i_loaded + f_idle * i_unload + f_off * i_off
    power_blend = lf * p_elec_loaded + f_idle * p_elec_unload + f_off * 0.03
    t2 = t1 * ratio ** ((spec.polytropic_n - 1.0) / spec.polytropic_n)
    fad = m_dot / air_density(P_ATM, 293.15) * 60.0

    return {
        "pressure_ratio": ratio,
        "eta_volumetric": eta_v,
        "mass_flow_kg_s": m_dot * lf,
        "fad_m3_min": fad * lf,
        "run_frac": rf,
        "electrical_power_kw": power_blend,
        "motor_current_a": i_blend,
        "current_loaded_a": i_loaded,
        "current_unloaded_a": i_unload,
        "discharge_temp_c": t2 - 273.15,
    }


DEFAULT_SPEC = CompressorSpec()
