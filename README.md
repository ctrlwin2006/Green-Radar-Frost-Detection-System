# 🛰️ Green Radar Frost Detection System
**AESS Sustainability Hackathon 2026 | Team: Ctrl+Win | Challenge 2**

> Passive Coherent Location (PCL) / GNSS-Reflectometry Radar for Smart Agricultural Frost Monitoring

---

## Problem Statement
Frost events cause ~$15B USD in global crop losses annually. Conventional sensors offer only point measurements with 30–60 minute warning windows — often too late for protective action. Active radar systems require spectrum licensing and consume excessive power, making them impractical for wide-scale agricultural use.

## Our Solution
A **Passive Coherent Location (PCL) radar** that exploits existing GPS L1 signals (1575.42 MHz) as illuminators of opportunity. No dedicated transmitter. No spectrum license. Total system power < 5W.

The system computes a **Frost Risk Index (FRI)** from three GNSS-derived features:

```
FRI = w1·Δε + w2·ΔT_surface + w3·Δτ_delay   →   FRI ∈ [0, 1]
```

| FRI Range | Status       |
|-----------|--------------|
| 0.00–0.50 | ✅ Safe      |
| 0.50–0.75 | ⚠️ Warning  |
| 0.75–1.00 | 🚨 Frost Danger |

---

## System Architecture

```
GNSS Satellites (GPS L1 1575 MHz)
        ↓ direct signal          ↓ ground reflection
   PCL Dual-Antenna Receiver
        ↓
   Edge Processor (Raspberry Pi)
   └── Python FRI Pipeline
        ↓
   4G / LoRa Uplink
        ↓
   Web Dashboard (Safe / Warning / Danger)
```

---

## Repository Structure

```
/
├── README.md
├── requirements.txt
├── src/
│   ├── gnss_signal.py        # GNSS signal simulation & cross-correlation
│   ├── dielectric_model.py   # Soil dielectric constant modeling
│   ├── fri_model.py          # Frost Risk Index computation
│   └── adaptive_monitor.py   # Adaptive duty-cycling power management
├── simulation/
│   └── frost_simulation.ipynb  # Full pipeline Jupyter notebook
├── results/
│   ├── 01_gnss_crosscorrelation.png
│   ├── 02_dielectric_profile.png
│   ├── 03_fri_timeseries.png
│   ├── 04_adaptive_power.png
│   └── 05_full_simulation_summary.png
├── dashboard/
│   └── app.py                # Flask web dashboard
└── docs/
    └── system_architecture.md
```

---

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Jupyter simulation notebook
```bash
cd simulation
jupyter notebook frost_simulation.ipynb
```
This runs the full pipeline and saves all plots to `/results/`.

### 3. Run individual modules (self-test)
```bash
python src/gnss_signal.py
python src/dielectric_model.py
python src/fri_model.py
python src/adaptive_monitor.py
```

### 4. Launch the web dashboard
```bash
cd dashboard
python app.py
# Open http://localhost:5000
```

---

## Sustainability Features

| Feature | Detail |
|---|---|
| **Zero RF Emissions** | Passive — no transmitter, no spectrum license |
| **Ultra-Low Power** | < 5W total, solar-operable |
| **Adaptive Duty-Cycling** | Up to 60% energy saving vs constant-on |
| **Spectrum Sustainability** | Reuses existing GNSS infrastructure |
| **Food Security Impact** | 30–60 min early warnings reduce crop loss |

---

## AI Usage Transparency
Some documentation and code scaffolding in this project was assisted by AI tools (Claude, GitHub Copilot). All AI-generated content was reviewed, validated, and tested by the team. Every module is understood and defensible by team members.

---

## Dependencies
See `requirements.txt`. Key libraries: `numpy`, `matplotlib`, `flask`, `jupyter`.

---

**Team: Ctrl+Win** | AESS Sustainability Hackathon 2026 | Challenge 2 — Green Radar
