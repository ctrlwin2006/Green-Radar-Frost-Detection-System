"""
adaptive_monitor.py
--------------------
Simulates the adaptive duty-cycling power management strategy.

Logic:
  - T > 8°C    → Low-risk sleep mode:   sample every 15 minutes
  - 4°C ≤ T ≤ 8°C → Elevated mode:     sample every  5 minutes
  - T < 4°C    → Continuous monitoring: sample every  1 minute

Power states:
  - Sleep mode:       0.5 W  (processor mostly off, periodic wake)
  - Active low:       2.0 W  (processing at reduced rate)
  - Active continuous:5.0 W  (full continuous operation)

This adaptive strategy reduces average power consumption by up to 60%
compared to always-on constant operation.

Team: Ctrl+Win | AESS Sustainability Hackathon 2026 | Challenge 2
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from dataclasses import dataclass
from typing import List


# ── Power states (Watts) ──────────────────────────────────────────────────────
POWER_SLEEP      = 0.5     # W — processor in deep sleep
POWER_ACTIVE_LOW = 2.0     # W — periodic sampling
POWER_ACTIVE_MAX = 5.0     # W — continuous monitoring

# ── Temperature thresholds (°C) ───────────────────────────────────────────────
TEMP_LOW_RISK    = 8.0     # above this → sleep mode
TEMP_HIGH_RISK   = 4.0     # below this → continuous mode

# ── Sampling intervals (minutes) ─────────────────────────────────────────────
INTERVAL_SLEEP   = 15
INTERVAL_LOW     = 5
INTERVAL_CONT    = 1


@dataclass
class MonitorState:
    """Represents the system state at a single time step."""
    time_min:       float
    temperature:    float
    mode:           str       # "sleep", "active_low", "continuous"
    power_w:        float
    sample_interval: int      # minutes
    is_sampling:    bool      # True if a measurement is taken this minute


def determine_mode(temperature: float) -> tuple:
    """
    Determine operating mode and power consumption from temperature.

    Returns
    -------
    mode     : str   — operating mode label
    power    : float — power consumption in Watts
    interval : int   — sampling interval in minutes
    """
    if temperature > TEMP_LOW_RISK:
        return "sleep", POWER_SLEEP, INTERVAL_SLEEP
    elif temperature > TEMP_HIGH_RISK:
        return "active_low", POWER_ACTIVE_LOW, INTERVAL_LOW
    else:
        return "continuous", POWER_ACTIVE_MAX, INTERVAL_CONT


def simulate_adaptive_monitoring(temp_profile: np.ndarray,
                                  time_minutes: np.ndarray) -> List[MonitorState]:
    """
    Simulate the adaptive monitoring system over an overnight period.

    Parameters
    ----------
    temp_profile : Array of temperatures (°C) at each minute
    time_minutes : Array of time values in minutes

    Returns
    -------
    states : List of MonitorState for each minute
    """
    states = []
    last_sample_time = -999   # force first sample

    for i, (t_min, temp) in enumerate(zip(time_minutes, temp_profile)):
        mode, power, interval = determine_mode(temp)

        # Determine if a sample is taken this minute
        is_sampling = (t_min - last_sample_time) >= interval
        if is_sampling:
            last_sample_time = t_min

        states.append(MonitorState(
            time_min=t_min,
            temperature=temp,
            mode=mode,
            power_w=power,
            sample_interval=interval,
            is_sampling=is_sampling,
        ))

    return states


def compute_power_summary(states: List[MonitorState]) -> dict:
    """
    Compute power consumption statistics.

    Returns dict with:
      - average_power_adaptive  (W)
      - average_power_constant  (W)
      - total_energy_adaptive   (Wh)
      - total_energy_constant   (Wh)
      - energy_saving_pct       (%)
      - sample_counts           (dict per mode)
    """
    duration_hours = len(states) / 60.0
    powers = np.array([s.power_w for s in states])

    avg_adaptive  = float(np.mean(powers))
    avg_constant  = POWER_ACTIVE_MAX
    energy_adapt  = avg_adaptive * duration_hours
    energy_const  = avg_constant * duration_hours
    saving_pct    = 100 * (1 - avg_adaptive / avg_constant)

    sample_counts = {"sleep": 0, "active_low": 0, "continuous": 0}
    for s in states:
        if s.is_sampling:
            sample_counts[s.mode] += 1

    return {
        "average_power_adaptive_w": round(avg_adaptive, 3),
        "average_power_constant_w": avg_constant,
        "total_energy_adaptive_wh": round(energy_adapt, 3),
        "total_energy_constant_wh": round(energy_const, 3),
        "energy_saving_pct":        round(saving_pct, 1),
        "total_samples":            sum(sample_counts.values()),
        "sample_counts_by_mode":    sample_counts,
        "duration_hours":           round(duration_hours, 2),
    }


def plot_adaptive_monitoring(states: List[MonitorState],
                              summary: dict,
                              save_path: str = None):
    """
    Plot operating mode timeline, power consumption, and temperature.
    """
    time_h   = np.array([s.time_min / 60 for s in states])
    temps    = np.array([s.temperature   for s in states])
    powers   = np.array([s.power_w       for s in states])

    # Mode colour mapping
    mode_colors = {
        "sleep":       "#4CAF50",
        "active_low":  "#FF9800",
        "continuous":  "#F44336",
    }
    mode_vals = {"sleep": 1, "active_low": 2, "continuous": 3}
    mode_series = np.array([mode_vals[s.mode] for s in states])

    fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
    fig.suptitle("Adaptive Duty-Cycling — Power Management Simulation",
                 fontsize=14, fontweight="bold", y=0.98)

    # ── Panel 1: Temperature ──────────────────────────────────────────────
    ax = axes[0]
    ax.plot(time_h, temps, color="#EF5350", linewidth=2, label="Temperature (°C)")
    ax.axhline(TEMP_LOW_RISK,  color="#4CAF50", linestyle="--", linewidth=1.2,
               label=f"Sleep threshold ({TEMP_LOW_RISK}°C)")
    ax.axhline(TEMP_HIGH_RISK, color="#FF9800", linestyle="--", linewidth=1.2,
               label=f"Continuous threshold ({TEMP_HIGH_RISK}°C)")
    ax.axhline(0, color="#B71C1C", linestyle=":", linewidth=1, alpha=0.6)
    ax.set_ylabel("Temperature (°C)", fontsize=10)
    ax.legend(fontsize=9, loc="lower left")
    ax.grid(True, alpha=0.25)

    # ── Panel 2: Operating mode ───────────────────────────────────────────
    ax = axes[1]
    for mode, val in mode_vals.items():
        mask = mode_series == val
        ax.fill_between(time_h, 0, val, where=mask,
                        color=mode_colors[mode], alpha=0.7, label=mode.replace("_", " ").title())
    ax.set_yticks([1, 2, 3])
    ax.set_yticklabels(["Sleep\n(15 min)", "Active Low\n(5 min)", "Continuous\n(1 min)"], fontsize=9)
    ax.set_ylabel("Operating Mode", fontsize=10)

    sleep_patch = mpatches.Patch(color="#4CAF50", alpha=0.7, label="Sleep (15 min interval)")
    low_patch   = mpatches.Patch(color="#FF9800", alpha=0.7, label="Active Low (5 min)")
    cont_patch  = mpatches.Patch(color="#F44336", alpha=0.7, label="Continuous (1 min)")
    ax.legend(handles=[sleep_patch, low_patch, cont_patch], fontsize=9, loc="lower left")
    ax.grid(True, alpha=0.25)

    # ── Panel 3: Power consumption ────────────────────────────────────────
    ax = axes[2]
    ax.plot(time_h, powers, color="#1E88E5", linewidth=1.8, label="Adaptive power (W)")
    ax.axhline(POWER_ACTIVE_MAX, color="#E53935", linestyle="--", linewidth=1.5,
               label=f"Constant-on power ({POWER_ACTIVE_MAX} W)")
    ax.fill_between(time_h, powers, POWER_ACTIVE_MAX, alpha=0.15,
                    color="#4CAF50", label=f"Saved energy ({summary['energy_saving_pct']}%)")
    ax.set_ylabel("Power (W)", fontsize=10)
    ax.set_xlabel("Time (hours from dusk)", fontsize=10)
    avg_line = ax.axhline(summary["average_power_adaptive_w"], color="#1565C0",
                           linestyle=":", linewidth=1.5,
                           label=f"Avg adaptive = {summary['average_power_adaptive_w']:.2f} W")
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(True, alpha=0.25)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"  Saved → {save_path}")
    plt.show()


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== Adaptive Monitor Self-Test ===\n")

    # Simulate 8-hour overnight period (minute resolution)
    t_min  = np.arange(0, 480)
    temps  = 12 - (14 / 480) * t_min + 2 * np.sin(t_min / 60)   # cooling night

    states  = simulate_adaptive_monitoring(temps, t_min)
    summary = compute_power_summary(states)

    print(f"  Duration          : {summary['duration_hours']} hours")
    print(f"  Avg adaptive power: {summary['average_power_adaptive_w']} W")
    print(f"  Avg constant power: {summary['average_power_constant_w']} W")
    print(f"  Energy saving     : {summary['energy_saving_pct']}%")
    print(f"  Total samples     : {summary['total_samples']}")
    print(f"  Samples by mode   : {summary['sample_counts_by_mode']}")
