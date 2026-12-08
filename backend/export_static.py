"""
export_static.py -- build a single self-contained HTML file of the digital twin.

The result (TwinAPU-portable.html) runs on any device with a browser: no Python,
no server, no network. Everything is inlined:

  * the dashboard markup + CSS
  * Chart.js (vendored, so charts work offline)
  * a JSON bundle of every data endpoint, captured from the live service
  * engine.js -- a JavaScript port of the physics, cost and simulator models
  * static-api.js -- answers the dashboard's /api/* calls from the bundle

Build:  cd backend && python export_static.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import app as api  # noqa: E402  (needs the path fix above)

FRONTEND = ROOT / "frontend"
OUT = ROOT / "TwinAPU-portable.html"
SITE = ROOT / "site" / "index.html"       # same page, served by the static host

HTML_SLOT = '<link rel="stylesheet" href="styles.css" />'
CHART_SLOT = '<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>'
JS_SLOT = '<script src="app.js"></script>'

RANGES = (24, 168, 720)
REPLAY_DAYS = 30          # history embedded for the replay panel, at 5-minute resolution


def clean(o):
    """JSON-safe: numpy scalars out, NaN/inf -> null."""
    if isinstance(o, float):
        return None if (o != o or o in (float("inf"), float("-inf"))) else o
    if isinstance(o, bool) or o is None or isinstance(o, (int, str)):
        return o
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if hasattr(o, "item"):                       # numpy scalar
        return clean(o.item())
    if hasattr(o, "tolist"):
        return clean(o.tolist())
    return o


def build_bundle() -> dict:
    seed = api.cost(api.CostRequest())
    return {
        "spec": clean(api.SPEC.as_dict()),
        "endpoints": {
            "/api/healthz": clean(api.healthz()),
            "/api/overview": clean(api.overview()),
            "/api/maintenance": clean(api.maintenance()),
            "/api/model": clean(api.model_card()),
            "/api/dataset": clean(api.dataset()),
            "/api/transfer": clean(api.transfer_study()),
        },
        "timeseries": {str(h): clean(api.timeseries(hours=h, max_points=480)) for h in RANGES},
        "replay": clean(api.replay(start=str(api.NOW - pd.Timedelta(days=REPLAY_DAYS)),
                                    end=None, step_minutes=5, max_points=10000)),
        "cost_seed": {
            "defaults": clean(seed["defaults"]),
            "live_reference": clean(seed["live_reference"]),
            "initial": clean(seed),
        },
    }


def main() -> None:
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
    app_js = (FRONTEND / "app.js").read_text(encoding="utf-8")
    engine_js = (FRONTEND / "engine.js").read_text(encoding="utf-8")
    static_js = (FRONTEND / "static-api.js").read_text(encoding="utf-8")
    chart_js = (FRONTEND / "vendor" / "chart.umd.min.js").read_text(encoding="utf-8")

    bundle = build_bundle()
    payload = json.dumps(bundle, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")

    for slot in (HTML_SLOT, CHART_SLOT, JS_SLOT):
        if slot not in html:
            raise SystemExit(f"index.html changed: missing {slot!r}")

    inline = (
        f'<script id="twin-bundle" type="application/json">{payload}</script>\n'
        f"<script>{engine_js}</script>\n"
        f"<script>{static_js}</script>\n"
        f"<script>{chart_js}</script>\n"
        f"<script>{app_js}</script>"
    )

    html = html.replace(HTML_SLOT, f"<style>{css}</style>")
    html = html.replace(CHART_SLOT, "")
    html = html.replace(JS_SLOT, inline)

    OUT.write_text(html, encoding="utf-8")
    SITE.parent.mkdir(exist_ok=True)
    SITE.write_text(html, encoding="utf-8")

    windows = bundle["endpoints"]["/api/overview"]["kpis"]
    print(f"built {OUT.name}: {OUT.stat().st_size / 1e6:.2f} MB")
    print(f"  wrote        {SITE.relative_to(ROOT)} (served by the static site)")
    print(f"  bundle data   {len(payload) / 1e3:.0f} kB  (timeseries for {', '.join(map(str, RANGES))} h, "
          f"replay {len(bundle['replay']['points'])} windows over {REPLAY_DAYS} d)")
    print(f"  chart.js      {len(chart_js) / 1e3:.0f} kB inlined")
    print(f"  as of         {bundle['endpoints']['/api/healthz']['as_of']}")
    print(f"  health        {windows['health']}  status {windows['status']}  "
          f"cost/yr ${windows['cost_per_year_usd']}")
    print("  open it directly in any browser -- no server needed")


if __name__ == "__main__":
    main()
