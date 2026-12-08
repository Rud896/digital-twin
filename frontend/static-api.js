/* TwinAPU static API — answers the dashboard's /api/* calls from the bundle that
   export_static.py embedded in the page, and computes cost/simulation in the
   browser with engine.js. Nothing leaves the device. */
(function () {
  window.__TWIN_STATIC__ = true;

  const node = document.getElementById("twin-bundle");
  const bundle = JSON.parse(node.textContent);
  window.__TWIN_SPEC__ = bundle.spec;

  const realFetch = window.fetch ? window.fetch.bind(window) : null;

  function jsonResponse(data, status) {
    return Promise.resolve(
      new Response(JSON.stringify(data), {
        status: status || 200,
        headers: { "Content-Type": "application/json" },
      })
    );
  }

  window.fetch = function (url, opts) {
    const raw = String(url);
    const path = raw.split("?")[0];
    if (path.indexOf("/api/") !== 0) {
      if (realFetch) return realFetch(url, opts);
      return jsonResponse({}, 404);
    }
    const method = ((opts && opts.method) || "GET").toUpperCase();

    if (method === "GET") {
      if (path === "/api/timeseries") {
        const q = new URLSearchParams(raw.split("?")[1] || "");
        const hours = q.get("hours") || "168";
        const set = bundle.timeseries;
        return jsonResponse(set[hours] || set["168"] || set[Object.keys(set)[0]]);
      }
      if (path === "/api/replay") {
        const q = new URLSearchParams(raw.split("?")[1] || "");
        const src = bundle.replay;
        if (!src) return jsonResponse({ detail: "no replay buffer in this build" }, 404);
        const from = q.get("start") ? new Date(q.get("start")).getTime() : null;
        const to = q.get("end") ? new Date(q.get("end")).getTime() : null;
        let pts = src.points.filter((p) => {
          const t = new Date(p.t).getTime();
          return (from === null || t >= from) && (to === null || t <= to);
        });
        let factor = Math.max(Math.round((+q.get("step_minutes") || src.step_minutes) / src.step_minutes), 1);
        if (factor > 1) pts = pts.filter((_, i) => i % factor === 0);
        const cap = +q.get("max_points") || 2000;
        while (pts.length > cap) { pts = pts.filter((_, i) => i % 2 === 0); factor *= 2; }
        if (!pts.length) return jsonResponse({ detail: "no windows in range" }, 404);
        return jsonResponse({
          from: pts[0].t, to: pts[pts.length - 1].t,
          step_minutes: src.step_minutes * factor, window_minutes: src.window_minutes || 5,
          available: src.available, points: pts, failures: src.failures || [],
        });
      }
      if (path === "/api/cost") return jsonResponse(bundle.cost_seed);
      if (bundle.endpoints[path]) return jsonResponse(bundle.endpoints[path]);
      return jsonResponse({ detail: "not found in static bundle" }, 404);
    }

    let body = {};
    try {
      body = opts && opts.body ? JSON.parse(opts.body) : {};
    } catch (e) {
      body = {};
    }
    if (path === "/api/cost") return jsonResponse(window.StaticEngine.cost(body, bundle.cost_seed));
    if (path === "/api/simulate") {
      const out = window.StaticEngine.simulate(body);
      out.comparison = body && body.compare === false
        ? null
        : window.StaticEngine.compareScenarios(body).delta;   // app.py returns compare_scenarios(...)["delta"]
      return jsonResponse(out);
    }
    return jsonResponse({ detail: "not found in static bundle" }, 404);
  };
})();
