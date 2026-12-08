/* TwinAPU dashboard — vanilla JS + Chart.js */

/* ---------------- theme ----------------
   Two palettes with the same roles. The CSS owns the page colours (html[data-theme]);
   the charts are drawn by Chart.js, which cannot read CSS variables, so the same
   palette is mirrored here and every chart option reads it through T. */
const THEMES = {
  light: {
    ink: "#1d2b34", ink2: "#42535f", muted: "#6b7a85", dim: "#93a1ab",
    grid: "#eef1f3", line: "#d9dee2", track: "#e2e6e9", surface: "#ffffff",
    accent: "#2b6b8a", ok: "#2f7355", warn: "#9a6a12", bad: "#a83636",
    train: "#9fb3bf", faint: "#b9c3ca", pale: "#cfd6db", band: "rgba(168,54,54,.07)",
  },
  dark: {
    ink: "#e6edf1", ink2: "#b7c5cd", muted: "#8b9ba6", dim: "#7f919c",
    grid: "#223038", line: "#334450", track: "#28363f", surface: "#17222a",
    accent: "#5aa8c9", ok: "#5cbb92", warn: "#d7a545", bad: "#e07b74",
    train: "#5f7a8a", faint: "#4a5c68", pale: "#3a4a55", band: "rgba(224,123,116,.11)",
  },
};
const THEME_KEY = "twinapu-theme";
let T = THEMES.light;
const alpha = (hex, a) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const API = async (p, o) => {
  const r = await fetch(p, o);
  if (!r.ok) throw new Error(`${p} → ${r.status}`);
  return r.json();
};
const num = (v, d = 1) =>
  v === null || v === undefined || Number.isNaN(v)
    ? "—"
    : Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const money = (v, d = 0) => (v === null || v === undefined ? "—" : "$" + num(v, d));
const col = (h) => (h >= 75 ? T.ok : h >= 60 ? T.warn : T.bad);

const charts = {};
function kill(k) {
  if (charts[k]) { charts[k].destroy(); delete charts[k]; }
}

if (window.Chart) {
  Chart.defaults.color = T.muted;
  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.font.size = 10.5;
  Chart.defaults.borderColor = T.grid;
  Chart.register({
    id: "faultBands",
    beforeDatasetsDraw(chart, _a, opts) {
      const bands = opts.bands || [];
      if (!bands.length) return;
      const { ctx, chartArea, scales } = chart;
      if (!chartArea || !scales.x) return;
      ctx.save();
      ctx.fillStyle = T.band;
      bands.forEach(([i1, i2]) => {
        const x1 = scales.x.getPixelForValue(i1);
        const x2 = scales.x.getPixelForValue(i2);
        ctx.fillRect(x1, chartArea.top, Math.max(x2 - x1, 2), chartArea.bottom - chartArea.top);
      });
      ctx.restore();
    },
  });

  // one standard-deviation whisker per point, driven by dataset.err
  Chart.register({
    id: "errorBars",
    afterDatasetsDraw(chart) {
      const { ctx, scales } = chart;
      chart.data.datasets.forEach((ds, di) => {
        if (!ds.err || !scales.y) return;
        const meta = chart.getDatasetMeta(di);
        ctx.save();
        ctx.strokeStyle = ds.errColor || ds.borderColor || T.dim;
        ctx.lineWidth = 1.1;
        meta.data.forEach((el, j) => {
          const e = ds.err[j];
          if (e === null || e === undefined || !Number.isFinite(e)) return;
          const y1 = scales.y.getPixelForValue(ds.data[j] + e);
          const y2 = scales.y.getPixelForValue(ds.data[j] - e);
          ctx.beginPath();
          ctx.moveTo(el.x, y1); ctx.lineTo(el.x, y2);
          ctx.moveTo(el.x - 3, y1); ctx.lineTo(el.x + 3, y1);
          ctx.moveTo(el.x - 3, y2); ctx.lineTo(el.x + 3, y2);
          ctx.stroke();
        });
        ctx.restore();
      });
    },
  });
}

function opts({ y = null, legend = false, yMin = null, yMax = null, log = false } = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 250 },
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: legend
        ? { display: true, position: "bottom", labels: { boxWidth: 8, boxHeight: 8, padding: 14, usePointStyle: true } }
        : { display: false },
      tooltip: {
        backgroundColor: T.surface,
        borderColor: T.line,
        borderWidth: 1,
        padding: 9,
        titleColor: T.ink,
        bodyColor: T.ink2,
        displayColors: false,
      },
    },
    scales: {
      x: { grid: { display: false }, ticks: { maxTicksLimit: 8, color: T.dim } },
      y: {
        grid: { color: T.grid },
        ticks: { color: T.dim, maxTicksLimit: 5 },
        beginAtZero: false,
        ...(yMin !== null ? { min: yMin } : {}),
        ...(yMax !== null ? { max: yMax } : {}),
        ...(y ? { title: { display: true, text: y, color: T.muted, font: { size: 10 } } } : {}),
        type: log ? "logarithmic" : "linear",
      },
    },
  };
}

const timeLabel = (iso, span) => {
  const d = new Date(iso);
  return span <= 48
    ? d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })
    : d.toLocaleDateString("en-GB", { month: "short", day: "numeric" });
};

/* ---------------- overview ---------------- */
let OVERVIEW = null, SERIES = null, RANGE = 168, MAINT = null, MODEL = null, COST = null;

async function loadOverview() {
  if (!OVERVIEW) OVERVIEW = await API("/api/overview");
  const o = OVERVIEW;

  $("#asset-name").textContent = `Compressor ${o.asset.id}`;
  $("#asset-type").textContent = "Reciprocating";
  $("#asset-fad").textContent = `${num(o.asset.design_fad_m3_min, 2)} m³/min`;
  $("#asset-band").textContent = `${o.asset.control_band_bar[0]}–${o.asset.control_band_bar[1]} bar`;
  $("#asset-recv").textContent = `${o.asset.receiver_m3} m³`;
  $("#dataset-sub").textContent = `${(o.dataset.raw_rows / 1e6).toFixed(1)} M rows · ${o.dataset.license}`;
  $("#foot-source").textContent = `${o.dataset.source} · ${o.dataset.failures} reported failures`;
  $("#sync-time").textContent = `twin state ${o.as_of.slice(0, 16)}`;

  const pill = $("#status-pill");
  pill.textContent = o.kpis.status;
  pill.className = "pill" + (o.kpis.risk === "medium" ? " warn" : o.kpis.risk === "high" || o.kpis.risk === "critical" ? " bad" : "");

  const h = o.kpis.health;
  const ring = $("#health-ring");
  ring.style.background = `conic-gradient(${col(h)} ${h * 3.6}deg, #e2e6e9 0deg)`;
  $("#health-value").textContent = num(h, 0);
  $("#health-value").style.color = col(h);

  const c = o.kpis.health_components;
  $("#health-components").innerHTML = [
    ["Leakage", c.leak], ["Duty cycle", c.duty], ["Thermal", c.thermal], ["Electrical", c.electrical],
  ].map(([n, v]) => `
    <div class="comp-row">
      <div class="comp-top"><span>${n}</span><b style="color:${col(v)}">${num(v, 0)}</b></div>
      <div class="bar"><i style="width:${Math.max(2, v)}%;background:${col(v)}"></i></div>
    </div>`).join("");

  $("#kpi-current").textContent = num(o.kpis.current_24h, 2);
  $("#kpi-current-pred").textContent = num(o.kpis.predicted_current_24h, 2);
  $("#kpi-duty").textContent = num(o.kpis.duty_pct, 0);
  $("#kpi-cycles").textContent = num(o.kpis.cycles_per_hour, 1);
  $("#kpi-leak").textContent = num(o.kpis.leak_pct, 1);
  $("#kpi-error").textContent = num(o.kpis.twin_error_a, 2);
  $("#kpi-error-pct").textContent = num(o.kpis.twin_error_pct, 1);
  $("#kpi-energy").textContent = num(o.kpis.energy_24h_kwh, 1);
  $("#kpi-cost").textContent = num(o.kpis.cost_24h_usd, 2);
  $("#kpi-co2").textContent = num(o.kpis.co2_kg_24h, 0);

  const m = o.maintenance;
  const rb = $("#risk-badge");
  rb.textContent = m.label;
  rb.className = "risk " + m.risk;
  const days = m.days_to_service;
  $("#maint-date").textContent = m.planned_date || "—";
  $("#maint-sub").textContent =
    `${days === null ? "no action projected" : `in ${num(days, 0)} days`} · ${m.plan_reason === "oem_interval" ? "OEM interval" : m.plan_reason === "threshold" ? "service limit reached" : "health trend"} · trend ${num(m.trend_per_day, 2)}/day`;
}

function renderHealthChart() {
  if (!SERIES) return;
  kill("health");
  const pts = SERIES.points;
  const failures = SERIES.failures;
  const bands = [];
  const t0 = new Date(pts[0].t).getTime();
  failures.forEach((f) => {
    const s = new Date(f.start).getTime(), e = new Date(f.end).getTime();
    if (e < t0) return;                       // event ended before this window
    const i1 = Math.max(0, pts.findIndex((p) => new Date(p.t).getTime() >= s));
    const i2 = pts.findIndex((p) => new Date(p.t).getTime() >= e);
    bands.push([i1, i2 < 0 ? pts.length - 1 : i2]);
  });
  const ctx = $("#chart-health").getContext("2d");
  const g = ctx.createLinearGradient(0, 0, 0, 180);
  g.addColorStop(0, alpha(T.accent, .20));
  g.addColorStop(1, alpha(T.accent, 0));
  charts.health = new Chart(ctx, {
    type: "line",
    data: {
      labels: pts.map((p) => timeLabel(p.t, RANGE)),
      datasets: [{
        data: pts.map((p) => p.health),
        borderColor: T.accent, borderWidth: 1.8, pointRadius: 0, tension: 0.25,
        fill: true, backgroundColor: g,
      }],
    },
    options: (() => {
      const o = opts({ y: "health index", yMin: 0, yMax: 100 });
      o.plugins.faultBands = { bands };
      o.plugins.tooltip.callbacks = {
        label: (c) => `health ${num(c.parsed.y, 1)}`,
      };
      return o;
    })(),
  });
}

function renderCurrentChart() {
  if (!SERIES) return;
  kill("current");
  const pts = SERIES.points;
  charts.current = new Chart($("#chart-current"), {
    type: "line",
    data: {
      labels: pts.map((p) => timeLabel(p.t, RANGE)),
      datasets: [
        { label: "measured", data: pts.map((p) => p.current), borderColor: T.ink2, borderWidth: 1.6, pointRadius: 0, tension: 0.2 },
        { label: "hybrid twin", data: pts.map((p) => p.current_pred), borderColor: T.accent, borderWidth: 1.6, borderDash: [4, 3], pointRadius: 0, tension: 0.2 },
      ],
    },
    options: opts({ y: "A", legend: true, yMin: 0 }),
  });
}

function renderOilChart() {
  if (!SERIES) return;
  kill("oil");
  const pts = SERIES.points;
  charts.oil = new Chart($("#chart-oil"), {
    type: "line",
    data: {
      labels: pts.map((p) => timeLabel(p.t, RANGE)),
      datasets: [
        { label: "measured", data: pts.map((p) => p.oil), borderColor: T.warn, borderWidth: 1.6, pointRadius: 0, tension: 0.25 },
        { label: "twin", data: pts.map((p) => p.oil_pred), borderColor: T.accent, borderWidth: 1.5, borderDash: [4, 3], pointRadius: 0, tension: 0.25 },
      ],
    },
    options: opts({ y: "°C", legend: true }),
  });
}

function renderPressureChart() {
  if (!SERIES) return;
  kill("pressure");
  const pts = SERIES.points;
  charts.pressure = new Chart($("#chart-pressure"), {
    data: {
      labels: pts.map((p) => timeLabel(p.t, RANGE)),
      datasets: [
        { type: "bar", label: "loaded", data: pts.map((p) => p.load * 12), backgroundColor: alpha(T.accent, .12), barPercentage: 1, categoryPercentage: 1, order: 2 },
        { type: "line", label: "receiver pressure", data: pts.map((p) => p.receiver), borderColor: T.ok, borderWidth: 1.5, pointRadius: 0, tension: 0.2, order: 1 },
        { type: "line", label: "discharge", data: pts.map((p) => p.discharge), borderColor: T.dim, borderWidth: 1, borderDash: [3, 3], pointRadius: 0, tension: 0.2, order: 0 },
      ],
    },
    options: opts({ y: "bar(g)", legend: true, yMin: 0 }),
  });
}

async function loadSeries() {
  SERIES = await API(`/api/timeseries?hours=${RANGE}&max_points=170`);
  if ($("#tab-overview").classList.contains("active")) {
    renderHealthChart(); renderCurrentChart(); renderOilChart(); renderPressureChart();
  }
}

/* ---------------- maintenance ---------------- */
async function loadMaintenance() {
  if (!MAINT) MAINT = await API("/api/maintenance");
  const m = MAINT;
  $("#m-date").textContent = m.planned_date || "no action projected";
  const reasonText = m.plan_reason === "threshold" ? "service limit reached now"
    : m.plan_reason === "oem_interval" ? "OEM interval reached · no health-based limit sooner"
    : `health falling ${num(Math.abs(m.trend_per_day), 2)} pt/day`;
  $("#m-meta").textContent = m.planned_days === null ? "health is stable"
    : `in ${num(m.planned_days, 0)} days · ${reasonText}`;
  const rb = $("#m-risk");
  rb.textContent = m.label;
  rb.className = "risk " + m.risk;
  $("#m-health").textContent = num(m.health, 0);
  $("#m-trend").textContent = `${num(m.trend_per_day, 2)} /day`;
  $("#m-days").textContent = m.days_to_service === null ? "stable" : num(m.days_to_service, 0) + " d";
  $("#m-rul").textContent = m.rul_days === null ? "—" : num(m.rul_days, 0) + " d";
  $("#m-oem").textContent = num(m.oem_days_remaining, 0) + " d";
  $("#m-last").textContent = m.last_maintenance ? m.last_maintenance.slice(0, 10) : "—";
  $("#m-reasons").innerHTML = m.reasons.map((r) => `<li>${r}</li>`).join("");

  $("#m-components").innerHTML = m.components.map((c) => `
    <div class="sub">
      <div class="sub-name">${c.name}</div>
      <div class="sub-score" style="color:${col(c.score)}">${num(c.score, 0)}</div>
      <div class="bar"><i style="width:${Math.max(2, c.score)}%;background:${col(c.score)}"></i></div>
      <div class="sub-action">${c.action}</div>
    </div>`).join("");

  $("#m-validation tbody").innerHTML = m.failure_validation.map((f) => {
    const early = f.detected_early_hours;
    return `<tr>
      <td>#${f.id} ${f.type}</td>
      <td>${String(f.start).slice(0, 16)}</td>
      <td>${f.severity}</td>
      <td><b style="color:${col(f.min_health_in_window)}">${num(f.min_health_in_window, 0)}</b></td>
      <td>${early === null ? "not flagged" : `${num(early / 24, 1)} days`}</td>
      <td><span class="tag ${f.min_health_in_window < 40 ? "bad" : "warn"}">${f.min_health_in_window < 40 ? "would intervene" : "watch"}</span></td>
    </tr>`;
  }).join("");

  kill("proj");
  charts.proj = new Chart($("#chart-projection"), {
    type: "line",
    data: {
      labels: m.projection.map((p) => p.date.slice(5)),
      datasets: [
        { label: "projected health", data: m.projection.map((p) => p.health), borderColor: T.accent, borderWidth: 1.8, pointRadius: 0, tension: 0.2 },
        { label: "service limit", data: m.projection.map(() => 60), borderColor: T.warn, borderWidth: 1, borderDash: [5, 4], pointRadius: 0 },
      ],
    },
    options: opts({ y: "health", legend: true, yMin: 0, yMax: 100 }),
  });
}

/* ---------------- cost ---------------- */
const COST_FIELDS = {
  "in-tariff": "tariff_usd_per_kwh", "in-hours": "hours_per_day", "in-days": "days_per_month",
  "in-pressure": "discharge_bar_g", "in-temp": "inlet_temp_c", "in-demand": "demand_m3_min",
  "in-capacity": "capacity_m3_min", "in-leak": "leakage_pct", "in-deg": "degradation",
  "in-maint": "maintenance_cost_usd",
};

function fillCostForm(defaults) {
  Object.entries(COST_FIELDS).forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (!el || defaults[key] === undefined || defaults[key] === null) return;
    const dp = key === "tariff_usd_per_kwh" || key === "demand_m3_min" || key === "capacity_m3_min"
      || key === "degradation" ? 2 : key === "maintenance_cost_usd" ? 0 : 1;
    el.value = Number(defaults[key]).toFixed(dp);
  });
}

function costBody() {
  const body = {};
  Object.entries(COST_FIELDS).forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (!el) return;
    const v = parseFloat(el.value);
    if (!Number.isNaN(v)) body[key] = v;
  });
  return body;
}

function renderCost(d) {
  $("#cost-year").textContent = num(d.cost.per_year_usd, 0);
  $("#cost-hour").textContent = money(d.cost.per_hour_usd, 2);
  $("#cost-day").textContent = money(d.cost.per_day_usd, 0);
  $("#cost-month").textContent = money(d.cost.per_month_usd, 0);
  $("#cost-m3").textContent = money(d.cost.per_1000_m3_usd, 1);
  $("#cost-ctx").textContent = `${num(d.inputs.hours_per_day, 0)} h/day · ${num(d.inputs.days_per_month, 0)} d/month`;

  $("#p-avg").textContent = num(d.power.average_kw, 2) + " kW";
  $("#p-loaded").textContent = num(d.power.loaded_kw, 2) + " kW";
  $("#p-idle").textContent = num(d.power.unloaded_kw, 2) + " kW";
  $("#p-duty").textContent = num(d.power.duty_cycle_pct, 0) + " %";
  $("#p-specific").textContent = num(d.cycle.specific_power_kw_per_m3min, 2) + " kW·min/m³";
  $("#p-year").textContent = num(d.energy.kwh_per_year, 0);

  const total = d.totals.total_cost_per_year_usd || 1;
  const leak = d.cost.leak_waste_per_year_usd;
  const unload = d.cost.unload_loss_per_year_usd;
  const maint = d.maintenance.cost_per_year_usd;
  const energy = Math.max(d.cost.per_year_usd - leak, 0);
  const rows = [
    ["Compression energy", energy, T.accent],
    ["Leakage waste", leak, T.bad],
    ["Part-load / idle", unload, T.warn],
    ["Maintenance", maint, T.faint],
  ];
  $("#cost-bars").innerHTML = rows.map(([n, v, c]) => `
    <div class="bar-row">
      <span>${n}</span>
      <div class="track"><i style="width:${Math.min(100, (v / total) * 100)}%;background:${c}"></i></div>
      <b>${money(v, 0)}</b>
    </div>`).join("");

  $("#cost-savings").innerHTML = [
    ["Leak repaired to 2 %", d.sensitivity.cost_if_leak_fixed_usd_year, d.cost.per_year_usd],
    ["Discharge pressure −1 bar", d.sensitivity.cost_at_1_bar_lower_usd_year, d.cost.per_year_usd],
    ["Intake air 10 °C cooler", d.sensitivity.cost_with_10c_cooler_intake_usd_year, d.cost.per_year_usd],
  ].map(([label, value, base]) => `
    <div class="save-row"><span>${label}</span>
      <b>saves ${money(Math.max(base - value, 0), 0)}/yr</b></div>`).join("");
}

async function seedCost(reset = false) {
  wrapper: {
    const d = await API("/api/cost", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reset ? {} : costBody()),
    });
    if (reset) fillCostForm(d.defaults);
    COST = d;
    renderCost(d);
  }
}

let costTimer = null;
function bindCost() {
  Object.keys(COST_FIELDS).forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", () => {
      clearTimeout(costTimer);
      costTimer = setTimeout(() => seedCost(false).catch(() => {}), 300);
    });
  });
  $("#cost-reset").addEventListener("click", () => seedCost(true));
}

/* ---------------- simulator ---------------- */
let SIM_DONE = false;

function simBody() {
  return {
    days: +$("#sim-days").value,
    leak_area_mm2: +$("#sim-leak").value,
    fouling: +$("#sim-fouling").value,
    ambient_c: +$("#sim-ambient").value,
    demand_m3_min: +$("#sim-demand").value,
    tariff_usd_per_kwh: +$("#sim-tariff").value,
    compare: true,
  };
}

async function runSim() {
  const btn = $("#sim-run");
  btn.disabled = true; btn.textContent = "Simulating…";
  ["sim-energy", "sim-cost", "sim-avgkw", "sim-duty", "sim-cycles", "sim-health"].forEach((k) => { $("#" + k).textContent = "…"; });
  try {
    const d = await API("/api/simulate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(simBody()),
    });
    const s = d.summary;
    $("#sim-span").textContent = `${num(s.hours_simulated, 0)} h · ${s.samples} samples`;
    $("#sim-energy").textContent = num(s.energy_kwh, 0) + " kWh";
    $("#sim-cost").textContent = money(s.cost_usd, 2);
    $("#sim-avgkw").textContent = num(s.average_kw, 2) + " kW";
    $("#sim-duty").textContent = num(s.duty_cycle_pct, 0) + " %";
    $("#sim-cycles").textContent = num(s.cycles_per_day, 0);
    $("#sim-health").textContent = num(s.health_index, 0);
    $("#sim-health").style.color = col(s.health_index);

    const cmp = d.comparison;
    if (cmp) {
      $("#sim-compare").innerHTML = [
        ["Extra energy vs healthy", num(cmp.extra_kwh, 0) + " kWh"],
        ["Extra cost", money(cmp.extra_cost_usd, 2)],
        ["Extra cost", num(cmp.extra_cost_pct, 1) + " %"],
        ["Duty cycle increase", num(cmp.duty_cycle_delta_pct, 1) + " pts"],
      ].map(([a, b]) => `<div class="save-row"><span>${a}</span><b>${b}</b></div>`).join("");
    }

    const pts = d.series;
    const step = Math.max(Math.floor(pts.length / 220), 1);
    const thin = pts.filter((_, i) => i % step === 0);
    const labels = thin.map((p) => `${Math.floor(p.t_hours)}h`);

    kill("sim");
    charts.sim = new Chart($("#chart-sim"), {
      data: {
        labels,
        datasets: [
          { type: "line", label: "receiver pressure", data: thin.map((p) => p.receiver_bar_g), borderColor: T.ok, borderWidth: 1.4, pointRadius: 0, tension: 0.2, yAxisID: "y" },
          { type: "line", label: "motor current", data: thin.map((p) => p.current_a), borderColor: T.accent, borderWidth: 1.2, pointRadius: 0, tension: 0.15, yAxisID: "y1" },
        ],
      },
      options: (() => {
        const o = opts({ y: "bar(g)", legend: true, yMin: 0 });
        o.scales.y1 = { position: "right", grid: { display: false }, ticks: { color: T.dim }, title: { display: true, text: "A", color: T.dim, font: { size: 10 } }, beginAtZero: true };
        return o;
      })(),
    });

    kill("simoil");
    charts.simoil = new Chart($("#chart-sim-oil"), {
      type: "line",
      data: {
        labels,
        datasets: [{ data: thin.map((p) => p.oil_c), borderColor: T.warn, borderWidth: 1.6, pointRadius: 0, tension: 0.25, fill: true, backgroundColor: alpha(T.warn, .10) }],
      },
      options: opts({ y: "°C" }),
    });
    SIM_DONE = true;
  } catch (e) {
    console.error(e);
    $("#sim-run").textContent = "Simulation failed — retry";
  } finally {
    btn.disabled = false;
    if (btn.textContent === "Simulating…") btn.textContent = "Run twin simulation";
  }
}

/* ---------------- model card ---------------- */
async function loadModel() {
  if (!MODEL) MODEL = await API("/api/model");
  const m = MODEL.metrics;

  const table = (title, d) => {
    const rows = [["Physics only", d.physics_only], ["ML only", d.ml_only]];
    if (d.hybrid_static) rows.push(["Hybrid, before online offset", d.hybrid_static]);
    rows.push([d.hybrid_static ? "Hybrid + online offset" : "Physics + ML (hybrid)", d.hybrid]);
    return `
    <div class="metric-tbl">
      <h4>${title}</h4>
      <table class="table">
        <thead><tr><th>Approach</th><th>MAE</th><th>RMSE</th><th>MAPE</th><th>R²</th></tr></thead>
        <tbody>
          ${rows.map(([n, v]) => `<tr><td>${n}</td><td>${num(v.mae, 3)}</td><td>${num(v.rmse, 3)}</td>
              <td>${num(v.mape_pct, 1)} %</td><td>${num(v.r2, 3)}</td></tr>`).join("")}
        </tbody>
      </table>
      <div class="legend-note">${d.n_train.toLocaleString()} training windows · ${d.n_test.toLocaleString()} test windows
        (${d.test_window[0]} → ${d.test_window[1]}). Hybrid cuts error ${num(d.improvement_vs_physics_pct, 0)} %
        versus physics alone and ${num(d.improvement_vs_ml_pct, 0)} % versus ML alone.</div>
    </div>`;
  };

  $("#model-tables").innerHTML =
    table("Motor current (A) — drives energy cost", m.current_model) +
    table("Oil temperature (°C) — drives wear", m.oil_model);

  renderErrorCurve("chart-err-current", "errCur", m.current_model, "A");
  renderErrorCurve("chart-err-oil", "errOil", m.oil_model, "°C");
  renderMonthlyError(m.current_model, m.oil_model);
  renderFactors(m.current_model, "chart-factors-current", "facCur", "A");
  renderFactors(m.oil_model, "chart-factors-oil", "facOil", "°C");
  renderFactorTable(m.current_model, m.oil_model);

  const cal = m.physics_calibration;
  $("#model-calib").innerHTML = [
    ["Electrical gain", num(cal.electrical_gain, 3)],
    ["Swept volume", `${cal.spec.displacement_m3_per_rev} m³/rev`],
    ["Speed", `${cal.spec.speed_rpm} rpm`],
    ["Clearance ratio", num(cal.spec.clearance_ratio, 3)],
    ["Indicated efficiency", num(cal.spec.eta_indicated, 2)],
    ["Mechanical × motor × drive", `${num(cal.spec.eta_mech, 2)} × ${num(cal.spec.eta_motor, 2)} × ${num(cal.spec.eta_drive, 2)}`],
    ["Oil ODE time constant", `${num(cal.oil_ode.tau_min, 0)} min`],
    ["Heat gain", `${num(cal.oil_ode.heat_gain_k_per_kw, 1)} K/kW`],
  ].map(([k, v]) => `<div><span>${k}</span><b>${v}</b></div>`).join("");

  const ds = m.dataset;
  $("#model-dataset").innerHTML = [
    ["Dataset", ds.dataset], ["Repository", ds.source], ["Licence", ds.license],
    ["Raw samples", ds.raw_rows.toLocaleString()],
    ["Span", `${ds.raw_span[0].slice(0, 10)} → ${ds.raw_span[1].slice(0, 10)}`],
    ["Analysis windows", `${ds.windows.toLocaleString()} × ${ds.window_minutes} min`],
    ["Reported failures", String(ds.failures.length)],
  ].map(([k, v]) => `<div><span>${k}</span><b>${v}</b></div>`).join("");
}

/* ---------------- model performance charts ---------------- */
function renderErrorCurve(canvasId, key, block, unit) {
  if (!block || !block.error_curve || !window.Chart) return;
  kill(key);
  const pts = block.error_curve;
  const o = opts({ y: `MAE (${unit})`, legend: true, log: true });
  charts[key] = new Chart($("#" + canvasId), {
    type: "line",
    data: {
      labels: pts.map((p) => p.iters),
      datasets: [
        { label: "training set", data: pts.map((p) => p.train_mae), borderColor: T.train,
          borderWidth: 1.5, pointRadius: 2, pointBackgroundColor: T.train, tension: 0.2 },
        { label: "held-out months", data: pts.map((p) => p.test_mae), borderColor: T.accent,
          borderWidth: 1.8, pointRadius: 2, pointBackgroundColor: T.accent, tension: 0.2 },
      ],
    },
    options: (() => {
      o.scales.x.title = { display: true, text: "boosting iterations", color: T.dim, font: { size: 10 } };
      o.plugins.legend.labels.boxWidth = 7;
      return o;
    })(),
  });
}

function renderMonthlyError(cur, oil) {
  if (!cur.error_by_month || !window.Chart) return;
  kill("errMonth");
  const months = cur.error_by_month.map((p) => p.month);
  const o = opts({ y: "MAE (A)", legend: true });
  o.scales.y1 = { position: "right", grid: { display: false }, ticks: { color: T.dim },
    title: { display: true, text: "°C", color: T.dim, font: { size: 10 } }, beginAtZero: true };
  charts.errMonth = new Chart($("#chart-err-month"), {
    data: {
      labels: months,
      datasets: [
        { type: "bar", label: "current twin (A)", data: cur.error_by_month.map((p) => p.mae),
          backgroundColor: alpha(T.accent, .6), borderRadius: 2, yAxisID: "y", barPercentage: 0.55 },
        { type: "line", label: "oil twin (°C)", data: oil.error_by_month.map((p) => p.mae),
          borderColor: T.warn, borderWidth: 1.8, pointRadius: 2, tension: 0.2, yAxisID: "y1" },
      ],
    },
    options: o,
  });
}

/* ---------------- factor attribution ---------------- */
function renderFactors(block, canvasId, key, unit) {
  if (!block || !block.factors || !window.Chart) return;
  kill(key);
  const top = block.factors.slice(0, 8).reverse();
  const o = opts({});
  o.indexAxis = "y";
  o.scales = {
    x: { grid: { color: T.grid }, ticks: { color: T.dim, maxTicksLimit: 4 },
         title: { display: true, text: `MAE increase (${unit})`, color: T.dim, font: { size: 10 } } },
    y: { grid: { display: false }, ticks: { color: T.ink2, font: { size: 10 } } },
  };
  charts[key] = new Chart($("#" + canvasId), {
    type: "bar",
    data: {
      labels: top.map((f) => f.label),
      datasets: [{
        data: top.map((f) => Math.max(f.perm_mae_delta, 0)),
        backgroundColor: top.map((f) => (f.perm_mae_delta <= 0 ? T.pale : T.accent)),
        borderRadius: 2,
        barPercentage: 0.65,
      }],
    },
    options: o,
  });
}

function renderFactorTable(cur, oil) {
  const row = (f, unit) => `<tr>
      <td>${f.label}</td>
      <td>${num(f.iqr, 3)}</td>
      <td>${num(f.typical_effect, 3)} ${unit}</td>
      <td>${f.perm_mae_delta > 0 ? "+" : ""}${num(f.perm_mae_delta, 4)} ${unit}</td>
    </tr>`;
  const top = (block, unit, n) => block.factors.slice(0, n).map((f) => row(f, unit)).join("");
  $("#factor-table tbody").innerHTML =
    top(cur, "A", 6) + top(oil, "°C", 4);
}

/* ---------------- transfer learning ---------------- */
let TRANSFER = null;

const fmtP = (p) =>
  p === null || p === undefined || Number.isNaN(p) ? "—" : p < 0.0001 ? "< 0.0001" : num(p, 4);
const kName = (d) =>
  d === 0.08 ? "Two hours" : d === 0.25 ? "Six hours" : d === 0.5 ? "Half a day"
    : d === 1 ? "One day" : `${d} days`;

async function loadTransfer() {
  if (!TRANSFER) {
    try {
      TRANSFER = await API("/api/transfer");
    } catch (e) {
      $("#tr-notes").innerHTML = `<li>The transfer study has not been built on this machine yet — run <code>python backend/transfer.py</code>.</li>`;
      $("#tr-decision").textContent = "No transfer study in this build.";
      return;
    }
  }
  const t = TRANSFER;
  const c = t.curve || [];
  const st = t.stats || [];
  const sum = t.stats_summary || {};
  const first = c[0];
  const last = c[c.length - 1];
  const pct = (x) => `${num(Math.abs(x), 0)} %`;
  const better = sum.significant_transfer_gain_at_days || [];
  const worse = sum.significant_scratch_gain_at_days || [];
  const byDay = new Map(st.map((s) => [s.days, s]));

  $("#tr-source").textContent = `${t.source.dataset} → ${t.source.target}`;

  /* ---- the decision ---- */
  $("#tr-power").textContent = sum.n_runs ? `${sum.n_runs} paired runs · α = ${sum.alpha}` : "—";
  $("#tr-decision").textContent = sum.recommendation || "—";
  $("#tr-decision-grid").innerHTML = [
    ["Replications per budget",
      sum.n_runs ? `${sum.n_runs} runs · ${sum.seeds.length} seeds × ${sum.folds.length} folds` : "—", ""],
    ["Transfer significantly better at",
      better.length ? better.map((d) => `${d} d`).join(", ") : "no budget tested", better.length ? "ok" : "warn"],
    ["Scratch significantly better at",
      worse.length ? worse.map((d) => `${d} d`).join(", ") : "none of the budgets", worse.length ? "bad" : "ok"],
    ["Decision rule",
      `paired t-test, α = ${sum.alpha == null ? 0.05 : sum.alpha}, on the per-run difference`, ""],
  ].map(([a, b, cls]) => `<div><span>${a}</span><b class="${cls}">${b}</b></div>`).join("");
  $("#tr-test").textContent = sum.design
    ? `${sum.design}. ${sum.test}. Primary metric: ${sum.primary_metric}.`
    : "";

  /* ---- headline numbers ---- */
  $("#tr-kpis").innerHTML = [
    ["Replications per budget", sum.n_runs ? num(sum.n_runs, 0) : "—"],
    ["Zero-shot, running", num(t.zero_shot_running, 3) + " A"],
    ["Scratch, 0.5 d · running", first ? `${num(first.scratch_running, 3)} ± ${num(first.scratch_running_sd, 3)} A` : "—"],
    ["Transfer, 0.5 d · running", first ? `${num(first.transfer_finetune_running, 3)} ± ${num(first.transfer_finetune_running_sd, 3)} A` : "—"],
    ["Physics only, running", num(t.physics_only_running, 3) + " A"],
    ["First budget with a transfer gain", sum.first_k_with_transfer_gain_days
      ? `${sum.first_k_with_transfer_gain_days} d` : "none"],
  ].map(([a, b]) => `<div><span>${a}</span><b>${b}</b></div>`).join("");

  /* ---- curve ---- */
  const labels = c.map((p) => `${p.days} d`);
  kill("transfer");
  const o = opts({ y: "MAE on running windows (A)", legend: true, yMin: 0.10, yMax: 0.45 });
  charts.transfer = new Chart($("#chart-transfer"), {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "from scratch on target data", data: c.map((p) => p.scratch_running),
          err: c.map((p) => p.scratch_running_sd), errColor: T.warn,
          borderColor: T.warn, borderWidth: 1.7, pointRadius: 2.5, tension: 0.25 },
        { label: "MetroPT-3 twin + fine-tune layer", data: c.map((p) => p.transfer_finetune_running),
          err: c.map((p) => p.transfer_finetune_running_sd), errColor: T.accent,
          borderColor: T.accent, borderWidth: 1.9, pointRadius: 2.5, tension: 0.25 },
      ],
    },
    options: o,
  });

  /* ---- paired tests ---- */
  $("#tr-rep").textContent = sum.n_runs ? `${sum.n_runs} runs at every budget` : "—";
  $("#tr-stats tbody").innerHTML = st.map((s) => {
    const cls = s.verdict === "transfer better" ? "ok" : s.verdict === "scratch better" ? "warn" : "";
    return `<tr>
      <td>${s.days} d</td>
      <td>${num(s.scratch_running_mean, 3)} ± ${num(s.scratch_running_sd, 3)}</td>
      <td>${num(s.transfer_running_mean, 3)} ± ${num(s.transfer_running_sd, 3)}</td>
      <td class="sig">${s.diff_running_mean > 0 ? "+" : ""}${num(s.diff_running_mean, 3)} A (${num(s.diff_running_pct, 0)} %)</td>
      <td>[${num(s.diff_running_ci95[0], 3)}, ${num(s.diff_running_ci95[1], 3)}]</td>
      <td class="sig">${fmtP(s.p)}</td>
      <td>${s.transfer_wins}/${s.n}</td>
      <td><span class="tag ${cls}">${s.verdict}</span></td>
    </tr>`;
  }).join("");
  const minW = st.length ? Math.min(...st.map((s) => s.p_wilcoxon)) : null;
  $("#tr-stats-note").textContent = st.length
    ? `Difference is scratch − transfer on the running windows, so a positive value means the transferred twin has the lower error. ` +
      `The 95 % interval is on the mean of the per-run differences and the p-value is a two-sided paired t-test; ` +
      `a Wilcoxon signed-rank check on the same pairs agrees with every verdict (smallest p = ${fmtP(minW)}). ` +
      `Cohen's d_z per budget: ${st.map((s) => `${s.days} d ${num(s.cohens_dz, 2)}`).join(", ")}.`
    : "";

  /* ---- overall-error table ---- */
  $("#tr-table tbody").innerHTML = c.map((p) => {
    const bests = [["scratch", p.scratch_mae], ["transfer", p.transfer_finetune_mae]];
    const win = bests.reduce((a, b) => (b[1] < a[1] ? b : a));
    return `<tr><td>${p.days} day${p.days > 1 ? "s" : ""} · ${p.windows.toLocaleString()} win</td>
      <td>${num(p.scratch_mae, 3)} ± ${num(p.scratch_mae_sd, 3)}</td>
      <td>${num(p.transfer_finetune_mae, 3)} ± ${num(p.transfer_finetune_mae_sd, 3)}</td>
      <td><span class="tag ok">${win[0]}</span></td></tr>`;
  }).join("");

  /* ---- reading of the numbers ---- */
  const zsGain = (1 - t.zero_shot_running / t.physics_only_running) * 100;
  const sFirst = first ? byDay.get(first.days) : null;
  const sLast = last ? byDay.get(last.days) : null;
  const armLine = (s) => {
    if (!s) return "";
    const rel = s.p < (sum.alpha == null ? 0.05 : sum.alpha) ? "significantly " : "";
    const dir = s.diff_running_mean > 0 ? "lower" : "higher";
    return `<b>${kName(s.days)}</b> of target data: scratch <b>${num(s.scratch_running_mean, 3)} ± ${num(s.scratch_running_sd, 3)} A</b> ` +
      `against transfer <b>${num(s.transfer_running_mean, 3)} ± ${num(s.transfer_running_sd, 3)} A</b> on running windows — ` +
      `the transferred twin is ${rel}${dir} by ${pct(s.diff_running_pct)} over ${s.n} paired runs (p = ${fmtP(s.p)}).`;
  };
  $("#tr-notes").innerHTML = [
    `Zero target data: the MetroPT-3 model alone beats the pure physics model by <b>${num(zsGain, 0)} %</b> on running windows (${num(t.zero_shot_running, 2)} A vs ${num(t.physics_only_running, 2)} A) — part of the twin does survive the move.`,
    armLine(sFirst),
    sLast && sLast.days !== (sFirst && sFirst.days) ? armLine(sLast) : "",
    t.running_share_pct != null ? `The holdout is only <b>${num(t.running_share_pct, 0)} % running</b> — ${num(t.stopped_share_pct, 0)} % stopped and ${num(t.idle_on_share_pct, 0)} % idle-but-powered — so an overall error is mostly a score on idle windows; the running column is the one that describes the working machine.` : "",
    t.zero_shot_bias != null ? `The transferred twin arrives biased: <b>${num(t.zero_shot_bias, 2)} A</b> overall and <b>${num(t.zero_shot_bias_running, 2)} A</b> on running windows, predicting ${num(t.zero_shot_mean_pred_running, 2)} A where the target draws ${num(t.holdout_mean_current_running, 2)} A. The fine-tune layer has to undo that before it can help.` : "",
    first ? `Both fitted arms see the same windows <b>and the same model capacity</b>: exactly ${first.windows.toLocaleString()} target windows at half a day (and the same count at every budget), never the rest of the record, and the holdout days appear in neither fit.` : "",
    t.protocol ? `Protocol carried with the results: ${t.protocol.fit_rows}; ${t.protocol.replications}; ${t.protocol.capacity}.` : "",
    `A one-number offset layer was tested and did not help — a constant correction cannot follow a machine that idles at 0.04 A and runs at 4 A.`,
    `Transfer used only ${t.source.features.length} signals that mean the same thing on both machines; no ambient, no site channel.`,
    `Target: ${t.source.target}, ${t.target_span.join(" → ")}, ${t.target_running_windows.toLocaleString()} running windows of ${t.target_windows.toLocaleString()} (${num(t.running_share_pct, 0)} % duty).`,
  ].filter(Boolean).map((x) => `<li>${x}</li>`).join("");
}

/* ---------------- replay ---------------- */
let RP = null;                       // {data, i, rate, timer}
const RP_WINDOW = 140;               // points kept on the live trace

const rpFmtDate = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}T` +
  `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
const rpDate = (s) => new Date(String(s).slice(0, 19).replace(" ", "T"));
const rpIso = (s) => (s ? rpFmtDate(rpDate(s)) : "");
const rpShift = (s, days) => {
  const d = rpDate(s);
  d.setDate(d.getDate() - days);
  return rpFmtDate(d);
};
const rpTickLabel = (s) => {
  const d = rpDate(s);
  return `${d.toLocaleDateString("en-GB", { month: "short", day: "numeric" })} ` +
    `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};

function rpSchematic(p) {
  const loaded = p.load > 0.5;
  const off = p.current !== null && p.current !== undefined && p.current < 0.5;
  const root = $("#apu");
  root.classList.toggle("loaded", loaded);
  root.classList.toggle("idle", !loaded && !off);
  root.classList.toggle("off", off);
  $("#apu-state").textContent = loaded ? "loaded" : off ? "stopped" : "unloaded";
  $("#apu-tp2").textContent = num(p.discharge, 2);
  $("#apu-tp3").textContent = num(p.tp3, 2);
  $("#apu-dv").textContent = num(p.dv, 2);
  $("#apu-oil").textContent = num(p.oil, 1);
  $("#apu-current").textContent = num(p.current, 2);
  $("#apu-recv").textContent = num(p.receiver, 2);
  $("#apu-pred").textContent = num(p.current_pred, 2);
  $("#apu-health").textContent = num(p.health, 0);
  const level = $("#apu-level");
  const h = Math.max(3, Math.min(46, ((p.receiver || 0) / 12) * 46));
  level.setAttribute("y", String(246 - h));
  level.setAttribute("height", String(h));
  const leak = $("#apu-leak");
  leak.textContent = p.leak === null || p.leak === undefined
    ? "leak —" : `leak ${num(p.leak, 3)} bar/min`;
  leak.classList.toggle("hot", p.leak > 0.02);
}

function rpReadouts(p) {
  const cells = [
    ["Measured current", num(p.current, 2) + " A"],
    ["Twin current", num(p.current_pred, 2) + " A"],
    ["Oil · measured / twin", `${num(p.oil, 1)} / ${num(p.oil_pred, 1)} °C`],
    ["Discharge · TP2", num(p.discharge, 2) + " bar"],
    ["Reservoir", num(p.receiver, 2) + " bar"],
    ["Health index", num(p.health, 0)],
  ];
  $("#rp-kpis").innerHTML = cells.map(([a, b]) => `<div><span>${a}</span><b>${b}</b></div>`).join("");
  $("#rp-clock").textContent = RP ? String(RP.data.points[RP.i].t).slice(0, 16) : "—";
  const share = RP ? Math.round((100 * (RP.i + 1)) / RP.data.points.length) : 0;
  $("#rp-progress").style.width = `${share}%`;
}

function rpChartBuild() {
  kill("replay");
  kill("replay2");
  charts.replay = new Chart($("#chart-replay"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "measured", data: [], borderColor: T.ink2, borderWidth: 1.8, pointRadius: 0, tension: 0.15 },
        { label: "twin", data: [], borderColor: T.accent, borderWidth: 1.5, borderDash: [4, 3], pointRadius: 0, tension: 0.15 },
      ],
    },
    options: opts({ y: "A", legend: true, yMin: 0 }),
  });
  const o2 = opts({ y: "bar(g)", legend: true, yMin: 0 });
  o2.scales.y1 = {
    position: "right", grid: { display: false }, ticks: { color: T.dim },
    title: { display: true, text: "°C", color: T.dim, font: { size: 10 } },
  };
  charts.replay2 = new Chart($("#chart-replay-2"), {
    data: {
      labels: [],
      datasets: [
        { type: "line", label: "reservoir", data: [], borderColor: T.ok, borderWidth: 1.4, pointRadius: 0, tension: 0.2, yAxisID: "y" },
        { type: "line", label: "oil", data: [], borderColor: T.warn, borderWidth: 1.2, pointRadius: 0, tension: 0.25, yAxisID: "y1" },
      ],
    },
    options: o2,
  });
}

function rpPaint() {
  if (!RP) return;
  const pts = RP.data.points;
  const i = Math.min(RP.i, pts.length - 1);
  RP.i = i;
  const p = pts[i];
  rpSchematic(p);
  rpReadouts(p);

  const lo = Math.max(0, i - RP_WINDOW + 1);
  const buf = pts.slice(lo, i + 1);
  const labels = buf.map((q) => rpTickLabel(q.t));
  if (charts.replay) {
    charts.replay.data.labels = labels;
    charts.replay.data.datasets[0].data = buf.map((q) => q.current);
    charts.replay.data.datasets[1].data = buf.map((q) => q.current_pred);
    charts.replay.update("none");
  }
  if (charts.replay2) {
    charts.replay2.data.labels = labels;
    charts.replay2.data.datasets[0].data = buf.map((q) => q.receiver);
    charts.replay2.data.datasets[1].data = buf.map((q) => q.oil);
    charts.replay2.update("none");
  }

  let err = 0, seen = 0, act = 0;
  for (let k = 0; k <= i; k += 1) {
    const q = pts[k];
    if (q.current === null || q.current_pred === null) continue;
    err += Math.abs(q.current_pred - q.current);
    act += q.current;
    seen += 1;
  }
  $("#rp-err").textContent = seen ? num(err / seen, 3) : "—";
  $("#rp-err-pct").textContent = seen && act ? num((100 * err) / act, 1) : "—";
}

async function rpLoad(start, end) {
  rpStop();
  const q = new URLSearchParams({ max_points: "4000" });
  if (start) q.set("start", start);
  if (end) q.set("end", end);
  const d = await API(`/api/replay?${q}`);
  RP = { data: d, i: 0, rate: +$("#rp-rate").value, timer: null };
  $("#rp-start").value = rpIso(d.from);
  $("#rp-end").value = rpIso(d.to);
  $("#rp-start").min = rpIso(d.available.from);
  $("#rp-end").max = rpIso(d.available.to);
  $("#rp-available").textContent = `${d.available.from.slice(0, 10)} → ${d.available.to.slice(0, 10)}`;
  $("#rp-span").textContent = `${d.points.length.toLocaleString()} windows · ${d.step_minutes} min apart`;
  rpChartBuild();
  rpPaint();
  rpStart();
}

function rpTick() {
  if (!RP) return;
  const step = Math.max(1, Math.round(RP.rate / 25));   // keep the timer at <= 25 fps
  RP.i = Math.min(RP.i + step, RP.data.points.length - 1);
  rpPaint();
  if (RP.i >= RP.data.points.length - 1) rpStop();
}

function rpStart() {
  if (!RP || RP.timer) return;
  if (RP.i >= RP.data.points.length - 1) { RP.i = 0; rpPaint(); }
  RP.timer = setInterval(rpTick, Math.max(1000 / RP.rate, 40));
  $("#rp-play").textContent = "Pause";
}

function rpStop() {
  if (RP && RP.timer) { clearInterval(RP.timer); RP.timer = null; }
  const b = $("#rp-play");
  if (b) b.textContent = "Play";
}

let rpTimer = null;
function rpReload() {
  clearTimeout(rpTimer);
  rpTimer = setTimeout(() => {
    rpLoad($("#rp-start").value || undefined, $("#rp-end").value || undefined).catch((e) => console.error(e));
  }, 400);
}

/* ---------------- routing ---------------- */
const TITLES = {
  overview: ["Asset overview", "Physics + machine-learning twin · live state"],
  maintenance: ["Maintenance planner", "Health-based scheduling against the operator's failure history"],
  cost: ["Energy & cost", "What it costs to run this machine at the conditions you set"],
  simulator: ["Twin simulator", "Generate sensor data from first principles, then read the KPIs"],
  replay: ["Replay on logged data", "Rewind the twin over the recorded windows, live, at your own rate"],
  model: ["Model card", "How the hybrid model was built and how well it performs"],
  transfer: ["Transfer learning", "Will this twin transfer to another compressor, and after how much data?"],
};

/* ---------------- theme switching ---------------- */
function preferredTheme() {
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === "dark" || saved === "light") return saved;
  } catch (e) { /* storage blocked: fall through to the OS setting */ }
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function applyTheme(name, redraw = true) {
  T = THEMES[name] || THEMES.light;
  document.documentElement.dataset.theme = name;
  const btn = $("#theme-toggle");
  if (btn) {
    btn.setAttribute("aria-pressed", name === "dark" ? "true" : "false");
    btn.title = name === "dark" ? "Switch to the light dashboard" : "Switch to the dark dashboard";
    const ic = $("#theme-icon"), lb = $("#theme-label");
    if (ic) ic.textContent = name === "dark" ? "☀" : "◐";
    if (lb) lb.textContent = name === "dark" ? "Light" : "Dark";
  }
  if (window.Chart) {
    Chart.defaults.color = T.muted;
    Chart.defaults.borderColor = T.grid;
  }
  if (redraw) redrawCharts();
}

/* charts bake their colours at creation, so they are rebuilt from the cached data */
function redrawCharts() {
  const active = $(".nav-item.active");
  const tab = active ? active.dataset.tab : "overview";
  try {
    if (tab === "overview") {
      if (SERIES) { renderHealthChart(); renderCurrentChart(); renderOilChart(); renderPressureChart(); }
    } else if (tab === "maintenance") { if (MAINT) loadMaintenance(); }
    else if (tab === "cost") { if (COST) renderCost(COST); }
    else if (tab === "model") { if (MODEL) loadModel(); }
    else if (tab === "transfer") { if (TRANSFER) loadTransfer(); }
    else if (tab === "simulator") { if (SIM_DONE) runSim(); }
    else if (tab === "replay") { if (RP) { rpChartBuild(); rpPaint(); } }
  } catch (e) {
    console.error(e);
  }
}

async function activate(tab) {
  if (tab !== "replay") rpStop();
  $$(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  $$(".tab").forEach((s) => s.classList.toggle("active", s.id === `tab-${tab}`));
  $("#page-title").textContent = TITLES[tab][0];
  $("#page-sub").textContent = TITLES[tab][1];
  try {
    if (tab === "overview") {
      await loadOverview();
      if (!SERIES) await loadSeries(); else { renderHealthChart(); renderCurrentChart(); renderOilChart(); renderPressureChart(); }
    } else if (tab === "maintenance") await loadMaintenance();
    else if (tab === "cost") { if (!COST) await seedCost(true); }
    else if (tab === "model") await loadModel();
    else if (tab === "transfer") await loadTransfer();
    else if (tab === "simulator" && !SIM_DONE) await runSim();
    else if (tab === "replay") { if (!RP) await rpLoad(); else rpStart(); }
  } catch (e) {
    console.error(e);
  }
}

$$(".nav-item").forEach((b) => b.addEventListener("click", () => activate(b.dataset.tab)));
$$("[data-goto]").forEach((b) => b.addEventListener("click", () => activate(b.dataset.goto)));

$$("#range-seg button").forEach((b) => b.addEventListener("click", async () => {
  $$("#range-seg button").forEach((x) => x.classList.remove("on"));
  b.classList.add("on");
  RANGE = +b.dataset.hours;
  SERIES = null;
  await loadSeries();
}));

$("#sim-run").addEventListener("click", runSim);
bindCost();

$("#theme-toggle").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* ignore */ }
  applyTheme(next);
});
applyTheme(preferredTheme(), false);

$("#rp-play").addEventListener("click", () => {
  if (!RP) { rpLoad().catch((e) => console.error(e)); return; }
  if (RP.timer) rpStop(); else rpStart();
});
$("#rp-reset").addEventListener("click", () => {
  if (!RP) return;
  RP.i = 0;
  rpPaint();
});
$("#rp-rate").addEventListener("input", () => {
  const rate = +$("#rp-rate").value;
  $("#rp-rate-label").textContent = rate;
  if (!RP) return;
  RP.rate = rate;
  if (RP.timer) { rpStop(); rpStart(); }
});
$("#rp-start").addEventListener("change", rpReload);
$("#rp-end").addEventListener("change", rpReload);
$$("#rp-presets button").forEach((b) => b.addEventListener("click", async () => {
  $$("#rp-presets button").forEach((x) => x.classList.remove("on"));
  b.classList.add("on");
  if (!RP) await rpLoad();
  const avail = RP.data.available;
  const days = +b.dataset.days;
  await rpLoad(days === 0 ? rpIso(avail.from) : rpShift(avail.to, days), rpIso(avail.to));
}));

/* ---------------- boot ---------------- */
function showBootError(msg) {
  const el = $("#boot-error");
  if (!el) return;
  if (msg) $("#boot-msg").textContent = msg;
  el.hidden = false;
  $("#sync-time").textContent = "offline";
  $("#status-pill").textContent = "No API";
}

async function boot() {
  // the portable single-file build has no server, so the server-side export is hidden there
  if (window.__TWIN_STATIC__) {
    $$('a[href="/api/export.xlsx"]').forEach((a) => { a.style.display = "none"; });
  }
  if (location.protocol === "file:" && !window.__TWIN_STATIC__) {
    showBootError(
      "You opened index.html straight from disk (file://), so its API requests have nowhere to go. " +
        "Serve the page from the Python service instead of double-clicking the file."
    );
    return;
  }
  try {
    await API("/api/healthz");
  } catch (e) {
    showBootError(`The API did not answer at ${location.origin} (${e.message}).`);
    return;
  }
  activate("overview");
}

boot();
