/* TwinAPU engine — browser port of backend/physics.py, backend/cost.py and
   backend/simulate.py. Used only by the single-file portable build, so the
   dashboard can run with no Python, no server and no network. */
(function () {
  const R_AIR = 287.05;
  const K_AIR = 1.40;
  const P_ATM = 1.01325;
  const RHO_REF = (P_ATM * 1e5) / (R_AIR * 293.15);

  const clip = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  const rd = (x, nd = 3) =>
    x === null || x === undefined || !isFinite(x) ? null : Math.round(Number(x) * 10 ** nd) / 10 ** nd;
  const spec = () => window.__TWIN_SPEC__;

  const airDensity = (pAbs, tK) => (pAbs * 1e5) / (R_AIR * tK);
  const volumetricEfficiency = (s, ratio) =>
    clip(1 - s.clearance_ratio * (Math.pow(ratio, 1 / s.polytropic_n) - 1), 0.35, 0.98);
  const isentropicWork = (t1, ratio) =>
    (K_AIR / (K_AIR - 1)) * R_AIR * t1 * (Math.pow(ratio, (K_AIR - 1) / K_AIR) - 1);
  const dischargeTemp = (t1, ratio, n) => t1 * Math.pow(ratio, (n - 1) / n);
  const currentFromPower = (p, s) => (p * 1000) / Math.max(Math.sqrt(3) * s.voltage_v * s.power_factor, 1e-6);
  const oilSteadyState = (q, amb, ua = 0.055) => amb + Math.max(q, 0) / Math.max(ua, 1e-6);

  /* ---------------- ideal cycle (physics.py) ---------------- */
  function idealCycle(s, pDisG, tInC, load) {
    const p1 = P_ATM;
    const p2 = pDisG + P_ATM;
    const ratio = Math.max(p2 / p1, 1.0001);
    const t1 = tInC + 273.15;
    const etaV = volumetricEfficiency(s, ratio);
    const rho1 = airDensity(p1, t1);
    const vSwept = (s.displacement_m3_per_rev * s.speed_rpm) / 60;
    const mDot = load ? etaV * vSwept * rho1 : 0;
    const wPoly = isentropicWork(t1, ratio) / s.eta_indicated;
    const pInd = (mDot * wPoly) / 1000;
    const pShaft = load ? pInd / s.eta_mech : 0;
    const pElec = load
      ? pShaft / (s.eta_motor * s.eta_drive)
      : s.unloaded_power_kw / (s.eta_motor * s.eta_drive);
    const current = currentFromPower(pElec, s);
    const t2 = load ? dischargeTemp(t1, ratio, s.polytropic_n) : t1;
    const fad = (mDot / airDensity(P_ATM, 293.15)) * 60;
    return {
      pressure_ratio: rd(ratio, 3),
      eta_volumetric: rd(etaV, 4),
      mass_flow_kg_s: rd(mDot, 6),
      fad_m3_min: rd(fad, 4),
      specific_work_kj_kg: rd(wPoly / 1000, 2),
      indicated_power_kw: rd(pInd, 4),
      shaft_power_kw: rd(pShaft, 4),
      electrical_power_kw: rd(pElec, 4),
      motor_current_a: rd(current, 3),
      discharge_temp_c: rd(t2 - 273.15, 2),
      specific_power_kw_per_m3min: fad > 1e-6 ? rd(pElec / fad, 4) : null,
      load: !!load,
    };
  }

  function healthAdjustedSpec(s, d) {
    d = clip(d, 0, 1);
    const o = Object.assign({}, s);
    o.clearance_ratio = s.clearance_ratio * (1 + 1.2 * d);
    o.eta_indicated = s.eta_indicated * (1 - 0.14 * d);
    o.eta_mech = s.eta_mech * (1 - 0.10 * d);
    o.eta_motor = s.eta_motor * (1 - 0.05 * d);
    o.unloaded_power_kw = s.unloaded_power_kw * (1 + 0.18 * d);
    return o;
  }

  function leakFlow(pAbs, areaMm2, tK = 298, cd = 0.72) {
    if (!(areaMm2 > 0)) return 0;
    const a = areaMm2 * 1e-6;
    const rho = airDensity(pAbs, tK);
    if (pAbs > 1.89) return cd * a * Math.sqrt(K_AIR * pAbs * 1e5 * rho);
    return cd * a * Math.sqrt(2 * (pAbs - P_ATM) * 1e5 * rho);
  }

  /* ---------------- cost model (cost.py) ---------------- */
  function specificPower(s, pDisG, tInC) {
    const ratio = (pDisG + P_ATM) / P_ATM;
    const etaV = volumetricEfficiency(s, ratio);
    const rhoSuc = airDensity(P_ATM, tInC + 273.15);
    const vSwept = (s.displacement_m3_per_rev * s.speed_rpm) / 60;
    const fad = ((etaV * vSwept * rhoSuc) / airDensity(P_ATM, 293.15)) * 60;
    const w = isentropicWork(tInC + 273.15, ratio) / s.eta_indicated / 1000;
    const pInd = (fad / 60) * airDensity(P_ATM, 293.15) * w;
    const pShaft = pInd / s.eta_mech;
    const pElec = pShaft / (s.eta_motor * s.eta_drive);
    return [pElec / Math.max(fad, 1e-9), fad];
  }

  function evaluateCost(inp) {
    const s = spec();
    const d = clip(inp.degradation || 0, 0, 1);
    const effPenalty = 1 + 0.22 * d;

    const sp = specificPower(s, inp.discharge_bar_g, inp.inlet_temp_c);
    const spKw = sp[0] * effPenalty;
    const fadCap = sp[1];

    const capacity = inp.capacity_m3_min ? Math.min(inp.capacity_m3_min, fadCap) : fadCap;
    const leakM3 = (capacity * inp.leakage_pct) / 100;
    const usefulM3 = Math.max(inp.demand_m3_min, 0);
    const totalM3 = usefulM3 + leakM3;

    const duty = Math.min(totalM3 / Math.max(capacity, 1e-9), 1);
    const pLoaded = spKw * capacity;
    const pUnloaded = s.unloaded_power_kw * effPenalty;

    const run = Math.min(duty * (1 + (inp.idle_ratio === undefined ? 1.3 : inp.idle_ratio)), 1);
    const idleFrac = Math.max(run - duty, 0);
    const offFrac = Math.max(1 - run, 0);

    const avgKw = duty * pLoaded + idleFrac * pUnloaded + offFrac * 0.03;
    const hoursDay = Math.max(inp.hours_per_day, 0);
    const energyDay = avgKw * hoursDay;
    const energyMonth = energyDay * inp.days_per_month;

    const costDay = energyDay * inp.tariff_usd_per_kwh;
    const costMonth = energyMonth * inp.tariff_usd_per_kwh;
    const costYear = costMonth * 12;

    const m3Day = totalM3 * 60 * hoursDay;
    const m3UsefulDay = usefulM3 * 60 * hoursDay;

    const leakEnergyDay = totalM3 ? (leakM3 / Math.max(totalM3, 1e-9)) * energyDay : 0;
    const leakCostYear = leakEnergyDay * inp.tariff_usd_per_kwh * inp.days_per_month * 12;

    const servicesPerYear = 365 / Math.max(inp.maintenance_interval_days, 1);
    const maintYear = servicesPerYear * inp.maintenance_cost_usd;

    const pressureSaving = 0.07 * costYear;
    const unloadPenaltyYear =
      idleFrac * pUnloaded * hoursDay * inp.days_per_month * 12 * inp.tariff_usd_per_kwh;

    const ideal = idealCycle(s, inp.discharge_bar_g, inp.inlet_temp_c, true);

    return {
      inputs: inp,
      cycle: {
        pressure_ratio: ideal.pressure_ratio,
        eta_volumetric: ideal.eta_volumetric,
        discharge_temp_c: ideal.discharge_temp_c,
        specific_power_kw_per_m3min: rd(spKw, 4),
        capacity_m3_min: rd(capacity, 3),
      },
      power: {
        loaded_kw: rd(pLoaded, 3),
        unloaded_kw: rd(pUnloaded, 3),
        duty_cycle_pct: rd(duty * 100, 1),
        idle_pct: rd(idleFrac * 100, 1),
        stopped_pct: rd(offFrac * 100, 1),
        average_kw: rd(avgKw, 3),
      },
      energy: {
        kwh_per_day: rd(energyDay, 2),
        kwh_per_month: rd(energyMonth, 2),
        kwh_per_year: rd(costYear / Math.max(inp.tariff_usd_per_kwh, 1e-9), 2),
      },
      cost: {
        per_hour_usd: rd(avgKw * inp.tariff_usd_per_kwh, 3),
        per_day_usd: rd(costDay, 2),
        per_month_usd: rd(costMonth, 2),
        per_year_usd: rd(costYear, 2),
        per_1000_m3_usd: rd((costDay / Math.max(m3Day, 1e-9)) * 1000, 3),
        per_1000_m3_useful_usd: rd((costDay / Math.max(m3UsefulDay, 1e-9)) * 1000, 3),
        leak_waste_per_year_usd: rd(leakCostYear, 2),
        leak_share_pct: rd((100 * leakM3) / Math.max(totalM3, 1e-9), 1),
        unload_loss_per_year_usd: rd(unloadPenaltyYear, 2),
      },
      maintenance: {
        services_per_year: rd(servicesPerYear, 2),
        cost_per_year_usd: rd(maintYear, 2),
      },
      totals: {
        total_cost_per_year_usd: rd(costYear + maintYear, 2),
        co2_kg_per_year: rd((costYear / Math.max(inp.tariff_usd_per_kwh, 1e-9)) * inp.co2_kg_per_kwh, 1),
      },
      sensitivity: {
        saving_per_bar_pressure_usd_year: rd(pressureSaving, 2),
        cost_if_leak_fixed_usd_year: rd(costYear - leakCostYear, 2),
        cost_at_1_bar_lower_usd_year: rd(costYear - pressureSaving, 2),
        cost_with_10c_cooler_intake_usd_year: rd(costYear * 0.98, 2),
      },
    };
  }

  /* ---------------- data generator (simulate.py) ---------------- */
  const LOADED = 1, IDLE = 0, STOPPED = -1;

  function demandProfile(hour) {
    if (hour < 5) return 0.12;
    if (hour >= 7 && hour < 9.5) return 1.0;
    if (hour >= 17 && hour < 19.5) return 0.95;
    if (hour >= 9.5 && hour < 17) return 0.6;
    if (hour >= 19.5 && hour < 23) return 0.45;
    return 0.25;
  }

  function mulberry32(seed) {
    let s = seed >>> 0;
    const next = () => {
      s = (s + 0x6d2b79f5) >>> 0;
      let t = s;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    return {
      normal(mu = 0, sd = 1) {
        const u = Math.max(next(), 1e-12);
        const v = next();
        return mu + sd * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
      },
    };
  }

  function simulate(cfgIn) {
    const cfg = Object.assign(
      {
        days: 3,
        dt_s: 10,
        leak_area_mm2: 0.08,
        fouling: 0.12,
        ambient_c: 22,
        demand_m3_min: 0.06,
        tariff_usd_per_kwh: 0.16,
        stop_delay_min: 6,
        seed: 7,
        compare: true,
      },
      cfgIn || {}
    );
    const base = spec();
    const rng = mulberry32(cfg.seed);
    const dt = cfg.dt_s;
    const steps = Math.floor((cfg.days * 86400) / dt);

    let pRes = 0.5 * (base.load_bar_g + base.unload_bar_g) + P_ATM;
    const tRecv = cfg.ambient_c + 10 + 273.15;
    let tOil = cfg.ambient_c + 30;
    let state = IDLE;
    let idleTime = 0;

    let energyKwh = 0, loadedSteps = 0, runSteps = 0, starts = 0, leakLossKg = 0;
    const rows = [];
    const demandBase = (cfg.demand_m3_min / 60) * RHO_REF;

    for (let k = 0; k < steps; k++) {
      const tS = k * dt;
      const hour = (tS / 3600) % 24;

      const foulingNow = Math.min(0.95, cfg.fouling + (0.05 * (tS / 86400)) / Math.max(cfg.days, 1e-9));
      const sp = healthAdjustedSpec(base, foulingNow);

      const prev = state;
      const pG = pRes - P_ATM;
      if (state === LOADED && pG >= base.unload_bar_g) {
        state = IDLE;
        idleTime = 0;
      } else if (state === IDLE) {
        idleTime += dt;
        if (pG <= base.load_bar_g) {
          state = LOADED;
          idleTime = 0;
        } else if (idleTime >= cfg.stop_delay_min * 60) {
          state = STOPPED;
          idleTime = 0;
        }
      } else if (state === STOPPED && pG <= base.restart_bar_g) {
        state = IDLE;
        idleTime = 0;
      }
      if (state === LOADED && prev !== LOADED) starts++;

      const cyc = idealCycle(sp, Math.max(pG, 0), cfg.ambient_c + 5, state === LOADED);
      if (state === LOADED) loadedSteps++;
      if (state !== STOPPED) runSteps++;

      const powerKw = state !== STOPPED ? cyc.electrical_power_kw : 0.03;
      const mIn = state === LOADED ? cyc.mass_flow_kg_s : 0;

      const mDemand = demandBase * demandProfile(hour);
      const mLeak = leakFlow(Math.max(pRes, P_ATM), cfg.leak_area_mm2);
      leakLossKg += mLeak * dt;

      let mTank = (pRes * 1e5 * base.receiver_m3) / (R_AIR * tRecv);
      mTank = Math.max(mTank + (mIn - mDemand - mLeak) * dt, 0);
      pRes = (mTank * R_AIR * tRecv) / (base.receiver_m3 * 1e5);

      energyKwh += (powerKw * dt) / 3600;

      let iMeas = state !== STOPPED ? cyc.motor_current_a : 0.04;
      iMeas += rng.normal(0, 0.04);

      const qGen = 0.42 * powerKw + 0.3 * (state === LOADED ? 1 : 0.2);
      tOil += ((oilSteadyState(qGen, cfg.ambient_c) - tOil) * dt) / 1500;
      tOil += rng.normal(0, 0.008);

      rows.push([
        tS,
        state === LOADED ? Math.max(pG, 0) : 0,
        pRes - P_ATM,
        tOil,
        Math.max(iMeas, 0.02),
        powerKw,
        state !== LOADED ? 1 : 0,
        state === LOADED ? 1 : 0,
      ]);
    }

    const stride = Math.max(Math.floor(60 / dt), 1);
    const sampled = [];
    for (let i = 0; i < rows.length; i += stride) sampled.push(rows[i]);

    const hours = cfg.days * 24;
    const duty = (100 * loadedSteps) / Math.max(steps, 1);
    const runPct = (100 * runSteps) / Math.max(steps, 1);
    const leakM3 = leakLossKg / RHO_REF;
    const cap = Math.max(base.design_fad_m3_min, 1e-6);
    const leakEnergy = energyKwh * Math.min(1, leakM3 / (cfg.days * 24 * 60) / cap);
    const leakPenalty = Math.min(38, cfg.leak_area_mm2 * 9);
    const health = clip(100 - leakPenalty - 32 * cfg.fouling, 5, 100);

    const mean = (arr, f) => arr.reduce((a, x) => a + f(x), 0) / Math.max(arr.length, 1);
    const loadedRows = sampled.filter((x) => x[7] > 0.5);

    return {
      config: cfg,
      summary: {
        hours_simulated: rd(hours, 2),
        samples: sampled.length,
        energy_kwh: rd(energyKwh, 2),
        cost_usd: rd(energyKwh * cfg.tariff_usd_per_kwh, 2),
        average_kw: rd(energyKwh / Math.max(hours, 1e-9), 3),
        duty_cycle_pct: rd(duty, 1),
        running_pct: rd(runPct, 1),
        cycles: starts,
        cycles_per_day: rd(starts / Math.max(cfg.days, 1e-9), 1),
        mean_oil_c: rd(mean(sampled, (x) => x[3]), 2),
        max_oil_c: rd(Math.max.apply(null, sampled.map((x) => x[3])), 2),
        mean_discharge_bar_g: rd(loadedRows.length ? mean(loadedRows, (x) => x[1]) : 0, 2),
        leak_loss_m3: rd(leakM3, 2),
        leak_cost_usd: rd(leakEnergy * cfg.tariff_usd_per_kwh, 2),
        health_index: rd(health, 1),
        fouling: rd(cfg.fouling, 3),
        leak_area_mm2: cfg.leak_area_mm2,
      },
      series: sampled.map((x) => ({
        t_hours: rd(x[0] / 3600, 3),
        discharge_bar_g: rd(x[1], 3),
        receiver_bar_g: rd(Math.max(x[2], 0), 3),
        oil_c: rd(x[3], 2),
        current_a: rd(x[4], 3),
        power_kw: rd(x[5], 3),
        running: x[7] > 0.5,
      })),
    };
  }

  function compareScenarios(baseCfg) {
    const healthy = simulate(Object.assign({}, baseCfg, { leak_area_mm2: 0, fouling: 0.02 }));
    const leaking = simulate(Object.assign({}, baseCfg, { leak_area_mm2: 1.4, fouling: 0.35 }));
    const dh = leaking.summary.energy_kwh - healthy.summary.energy_kwh;
    return {
      healthy: healthy.summary,
      leaking: leaking.summary,
      delta: {
        extra_kwh: rd(dh, 2),
        extra_cost_usd: rd(dh * baseCfg.tariff_usd_per_kwh, 2),
        extra_cost_pct: rd((100 * dh) / Math.max(healthy.summary.energy_kwh, 1e-9), 1),
        duty_cycle_delta_pct: rd(leaking.summary.duty_cycle_pct - healthy.summary.duty_cycle_pct, 1),
      },
    };
  }

  window.StaticEngine = {
    idealCycle,
    evaluateCost,
    simulate,
    compareScenarios,
    spec,
    /* POST /api/cost against the embedded defaults */
    cost(req, seed) {
      const inputs = Object.assign({}, seed.defaults, req || {});
      const out = evaluateCost(inputs);
      out.defaults = seed.defaults;
      out.live_reference = seed.live_reference;
      return out;
    },
  };
})();
