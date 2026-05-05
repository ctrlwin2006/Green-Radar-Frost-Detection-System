"""
app.py
------
Flask web dashboard for the Green Radar Frost Detection System.
Displays real-time Frost Risk Index with Safe / Warning / Danger indicators.

In production this would consume live data from the edge processor.
For hackathon demo: simulates live data updates every 30 seconds.

Run:
    pip install flask
    python app.py
Then open: http://localhost:5000

Team: Ctrl+Win | AESS Sustainability Hackathon 2026 | Challenge 2
"""

from flask import Flask, jsonify, render_template_string
import math, time, random

app = Flask(__name__)

# ── Simulated sensor state (replaces real hardware feed) ──────────────────────
_start_time = time.time()

def get_simulated_readings() -> dict:
    """
    Generate physically realistic simulated sensor readings.
    Simulates an overnight cooling scenario over 8 virtual hours,
    cycling every 8 real minutes for demo purposes.
    """
    elapsed_sec   = time.time() - _start_time
    cycle_sec     = 480                             # 8 real minutes = 8 virtual hours
    t_frac        = (elapsed_sec % cycle_sec) / cycle_sec   # 0 → 1 over one cycle
    virtual_hours = t_frac * 8                     # 0–8 hours

    # Cooling temperature profile
    temperature = 10.0 - 12.0 * (t_frac ** 1.6) + random.gauss(0, 0.3)
    temperature += 1.5 * math.exp(-((virtual_hours - 7.5) ** 2) / 0.5)  # dawn recovery

    # Dielectric constant (simplified)
    if temperature >= 0:
        eps = 3.5 + 0.30 * 80.0 * max(0, min(1, (temperature + 2) / 5))
    else:
        freeze_frac = 1 / (1 + math.exp(1.5 * temperature))
        liquid = 0.30 * (0.05 + 0.95 * freeze_frac)
        ice    = 0.30 - liquid
        eps    = 3.5 + liquid * 80.0 + ice * 3.2

    # GNSS delay anomaly
    tau = 2.0 * math.exp(-((virtual_hours - 5) ** 2) / 2) + random.gauss(0, 0.15)
    tau = max(0, min(5, tau))

    # FRI computation
    d_eps  = max(0, min(1, (25 - eps)  / (25 - 3.5)))
    d_temp = max(0, min(1, (8 - temperature) / (8 - (-5))))
    d_tau  = max(0, min(1, tau / 5.0))
    fri    = 0.45 * d_eps + 0.35 * d_temp + 0.20 * d_tau
    fri    = max(0, min(1, fri))

    if fri < 0.50:
        status, color = "Safe", "#2E7D32"
    elif fri < 0.75:
        status, color = "Warning", "#E65100"
    else:
        status, color = "Frost Danger", "#B71C1C"

    return {
        "timestamp":    time.strftime("%H:%M:%S"),
        "virtual_hour": round(virtual_hours, 2),
        "temperature":  round(temperature, 1),
        "epsilon":      round(eps, 2),
        "tau_ns":       round(tau, 2),
        "fri":          round(fri, 3),
        "status":       status,
        "color":        color,
        "advice":       _get_advice(status),
    }


def _get_advice(status: str) -> str:
    return {
        "Safe":         "No action needed. System monitoring every 15 minutes.",
        "Warning":      "Temperature dropping. Prepare frost protection equipment.",
        "Frost Danger": "🚨 ACTIVATE frost irrigation or deploy crop covers immediately!",
    }.get(status, "")


# ── HTML template ─────────────────────────────────────────────────────────────
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Green Radar — Frost Risk Dashboard</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');

  :root {
    --safe:    #2E7D32; --safe-bg:    #E8F5E9;
    --warn:    #E65100; --warn-bg:    #FFF3E0;
    --danger:  #B71C1C; --danger-bg:  #FFEBEE;
    --dark:    #0D1117;
    --card:    #161B22;
    --border:  #30363D;
    --text:    #E6EDF3;
    --muted:   #8B949E;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'DM Sans', sans-serif;
    background: var(--dark);
    color: var(--text);
    min-height: 100vh;
    padding: 2rem;
  }
  header {
    display: flex; align-items: center; gap: 1rem;
    border-bottom: 1px solid var(--border);
    padding-bottom: 1rem; margin-bottom: 2rem;
  }
  .radar-icon { font-size: 2rem; }
  h1 { font-family: 'Space Mono', monospace; font-size: 1.2rem; font-weight: 700; }
  h1 span { color: var(--muted); font-size: 0.85rem; font-weight: 400; display: block; margin-top: 2px; }

  .grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 1rem; margin-bottom: 1.5rem; }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.25rem;
  }
  .card-label { font-size: 0.75rem; color: var(--muted); text-transform: uppercase;
                letter-spacing: 0.08em; margin-bottom: 0.5rem; font-family: 'Space Mono', monospace; }
  .card-value { font-size: 2rem; font-weight: 600; font-family: 'Space Mono', monospace; }
  .card-unit  { font-size: 0.85rem; color: var(--muted); margin-left: 4px; }

  /* FRI meter card — full width */
  .fri-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
  }
  .fri-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
  .fri-title  { font-family: 'Space Mono', monospace; font-size: 0.85rem; color: var(--muted); text-transform: uppercase; }
  .fri-value  { font-family: 'Space Mono', monospace; font-size: 2.5rem; font-weight: 700; }
  .fri-bar-bg { background: #21262D; border-radius: 999px; height: 14px; overflow: hidden; margin-bottom: 0.75rem; }
  .fri-bar-fg { height: 100%; border-radius: 999px; transition: width 1s ease, background 1s ease; }
  .fri-labels { display: flex; justify-content: space-between; font-size: 0.7rem; color: var(--muted);
                font-family: 'Space Mono', monospace; }

  /* Status badge */
  .status-card {
    border-radius: 10px;
    padding: 1.25rem 1.75rem;
    margin-bottom: 1.5rem;
    display: flex; align-items: center; gap: 1rem;
    border: 2px solid;
    transition: background 1s ease, border-color 1s ease;
  }
  .status-dot { width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0;
                animation: pulse 1.5s infinite; }
  @keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.6;transform:scale(1.3)} }
  .status-text { font-family: 'Space Mono', monospace; font-size: 1.1rem; font-weight: 700; }
  .status-advice { font-size: 0.875rem; color: var(--muted); margin-top: 4px; }

  .timestamp { font-size: 0.75rem; color: var(--muted); font-family: 'Space Mono', monospace;
               text-align: right; margin-top: 1rem; }
  .refresh-note { font-size: 0.72rem; color: var(--muted); text-align: center; margin-top: 2rem; }
</style>
</head>
<body>

<header>
  <div class="radar-icon">🛰️</div>
  <div>
    <h1>Green Radar — Frost Detection System
      <span>Ctrl+Win | AESS Hackathon 2026 | Challenge 2 | PCL / GNSS-R</span>
    </h1>
  </div>
</header>

<!-- Status Banner -->
<div class="status-card" id="statusCard">
  <div class="status-dot" id="statusDot"></div>
  <div>
    <div class="status-text" id="statusText">Loading...</div>
    <div class="status-advice" id="statusAdvice"></div>
  </div>
</div>

<!-- FRI Meter -->
<div class="fri-card">
  <div class="fri-header">
    <span class="fri-title">Frost Risk Index (FRI)</span>
    <span class="fri-value" id="friValue">—</span>
  </div>
  <div class="fri-bar-bg">
    <div class="fri-bar-fg" id="friBars" style="width:0%"></div>
  </div>
  <div class="fri-labels">
    <span>0.0 — Safe</span>
    <span>0.5 — Warning</span>
    <span>0.75 — Frost Danger — 1.0</span>
  </div>
</div>

<!-- Sensor Readings -->
<div class="grid">
  <div class="card">
    <div class="card-label">Surface Temperature</div>
    <div class="card-value" id="tempVal">—<span class="card-unit">°C</span></div>
  </div>
  <div class="card">
    <div class="card-label">Soil Dielectric (ε)</div>
    <div class="card-value" id="epsVal">—</div>
  </div>
  <div class="card">
    <div class="card-label">GNSS Delay Anomaly</div>
    <div class="card-value" id="tauVal">—<span class="card-unit">ns</span></div>
  </div>
</div>

<div class="timestamp" id="tsVal">Last updated: —</div>
<div class="refresh-note">Auto-refreshes every 5 seconds · Synthetic demo data</div>

<script>
const STATUS_STYLES = {
  "Safe":         { bg: "#0D3318", border: "#2E7D32", dot: "#4CAF50", text: "#4CAF50", bar: "#4CAF50" },
  "Warning":      { bg: "#2D1A00", border: "#E65100", dot: "#FF9800", text: "#FF9800", bar: "#FF9800" },
  "Frost Danger": { bg: "#2D0A0A", border: "#B71C1C", dot: "#F44336", text: "#F44336", bar: "#F44336" },
};

async function refresh() {
  try {
    const r = await fetch('/api/readings');
    const d = await r.json();
    const s = STATUS_STYLES[d.status] || STATUS_STYLES["Safe"];

    // Status card
    const card = document.getElementById('statusCard');
    card.style.background   = s.bg;
    card.style.borderColor  = s.border;
    document.getElementById('statusDot').style.background  = s.dot;
    document.getElementById('statusText').style.color      = s.text;
    document.getElementById('statusText').textContent      = d.status;
    document.getElementById('statusAdvice').textContent    = d.advice;

    // FRI
    document.getElementById('friValue').textContent        = d.fri.toFixed(3);
    document.getElementById('friValue').style.color        = s.text;
    document.getElementById('friBars').style.width         = (d.fri * 100).toFixed(1) + '%';
    document.getElementById('friBars').style.background    = s.bar;

    // Sensors
    document.getElementById('tempVal').innerHTML = d.temperature + '<span class="card-unit">°C</span>';
    document.getElementById('epsVal').textContent = d.epsilon;
    document.getElementById('tauVal').innerHTML   = d.tau_ns + '<span class="card-unit">ns</span>';
    document.getElementById('tsVal').textContent  = 'Last updated: ' + d.timestamp;
  } catch(e) { console.error(e); }
}

refresh();
setInterval(refresh, 5000);
</script>
</body>
</html>
"""

@app.route("/")
def dashboard():
    return render_template_string(DASHBOARD_HTML)

@app.route("/api/readings")
def readings():
    return jsonify(get_simulated_readings())

if __name__ == "__main__":
    print("🛰️  Green Radar Dashboard running at http://localhost:5000")
    app.run(debug=True, port=5000)
