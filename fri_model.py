"""
fri_model.py
------------
Computes the Frost Risk Index (FRI) from three weighted signal features:

    FRI = w1·Δε + w2·ΔT_surface + w3·Δτ_delay  →  FRI ∈ [0, 1]

Where:
  Δε        = normalised dielectric constant change (from baseline)
  ΔT_surface= normalised surface temperature deviation below threshold
  Δτ_delay  = normalised GNSS signal delay anomaly (atmospheric refractivity)

FRI Thresholds:
  0.00 – 0.50 → Safe      (green)
  0.50 – 0.75 → Warning   (amber)
  0.75 – 1.00 → Frost Danger (red)

Team: Ctrl+Win | AESS Sustainability Hackathon 2026 | Challenge 2
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from dataclasses import dataclass


# ── FRI classification thresholds ────────────────────────────────────────────
FRI_SAFE_MAX    = 0.50
FRI_WARNING_MAX = 0.75
# FRI > 0.75 → Frost Danger

# ── Default weights (tunable per crop type) ───────────────────────────────────
DEFAULT_WEIGHTS = {
    "w1": 0.45,   # dielectric constant change  — strongest physical indicator
    "w2": 0.35,   # surface temperature deviation
    "w3": 0.20,   # GNSS signal delay anomaly
}

CROP_WEIGHTS = {
    "wheat":      {"w1": 0.40, "w2": 0.40, "w3": 0.20},
    "citrus":     {"w1": 0.50, "w2": 0.30, "w3": 0.20},
    "vegetables": {"w1": 0.45, "w2": 0.35, "w3": 0.20},
    "grapes":     {"w1": 0.35, "w2": 0.45, "w3": 0.20},
}


@dataclass
class FRIResult:
    """Container for a single FRI computation result."""
    fri:        float
    status:     str          # "Safe", "Warning", "Frost Danger"
    delta_eps:  float        # normalised Δε feature
    delta_temp: float        # normalised ΔT feature
    delta_tau:  float        # normalised Δτ feature
    weights:    dict


def normalise_delta_epsilon(eps_current: float,
                             eps_baseline: float = 25.0,
                             eps_frozen:   float = 3.5) -> float:
    """
    Normalise dielectric constant change to [0, 1].
    0 → no change from baseline (wet soil)
    1 → fully frozen soil dielectric
    """
    delta = eps_baseline - eps_current                  # positive when freezing
    max_delta = eps_baseline - eps_frozen               # maximum possible drop
    return float(np.clip(delta / max_delta, 0.0, 1.0))


def normalise_delta_temperature(temp_c: float,
                                 safe_temp: float = 8.0,
                                 danger_temp: float = -5.0) -> float:
    """
    Normalise surface temperature deviation to [0, 1].
    0 → temperature at or above safe threshold (8°C)
    1 → temperature at or below danger threshold (−5°C)
    """
    delta = safe_temp - temp_c                          # positive as it gets colder
    max_delta = safe_temp - danger_temp
    return float(np.clip(delta / max_delta, 0.0, 1.0))


def normalise_delta_tau(tau_anomaly_ns: float,
                         max_anomaly_ns: float = 5.0) -> float:
    """
    Normalise GNSS signal delay anomaly (in nanoseconds) to [0, 1].
    Temperature inversions near the surface increase refractivity,
    causing measurable delay anomalies — a known frost precursor.

    0 → no delay anomaly
    1 → maximum expected anomaly (5 ns, empirically derived)
    """
    return float(np.clip(abs(tau_anomaly_ns) / max_anomaly_ns, 0.0, 1.0))


def classify_fri(fri: float) -> str:
    """Map FRI value to human-readable risk label."""
    if fri < FRI_SAFE_MAX:
        return "Safe"
    elif fri < FRI_WARNING_MAX:
        return "Warning"
    else:
        return "Frost Danger"


def compute_fri(eps_current: float,
                temp_c: float,
                tau_anomaly_ns: float,
                crop_type: str = "vegetables") -> FRIResult:
    """
    Compute the Frost Risk Index for a single measurement point.

    Parameters
    ----------
    eps_current    : Current soil dielectric constant (from GNSS reflectometry)
    temp_c         : Current surface temperature (°C)
    tau_anomaly_ns : GNSS signal delay anomaly (nanoseconds)
    crop_type      : Crop type — selects calibrated weights

    Returns
    -------
    FRIResult dataclass
    """
    weights = CROP_WEIGHTS.get(crop_type, DEFAULT_WEIGHTS)

    # Compute normalised features
    d_eps  = normalise_delta_epsilon(eps_current)
    d_temp = normalise_delta_temperature(temp_c)
    d_tau  = normalise_delta_tau(tau_anomaly_ns)

    # Weighted sum → FRI
    fri = (weights["w1"] * d_eps
         + weights["w2"] * d_temp
         + weights["w3"] * d_tau)
    fri = float(np.clip(fri, 0.0, 1.0))

    return FRIResult(
        fri=fri,
        status=classify_fri(fri),
        delta_eps=d_eps,
        delta_temp=d_temp,
        delta_tau=d_tau,
        weights=weights,
    )


def compute_fri_timeseries(eps_profile:  np.ndarray,
                            temp_profile: np.ndarray,
                            tau_profile:  np.ndarray,
                            crop_type:    str = "vegetables") -> np.ndarray:
    """
    Compute FRI for each time step in overnight profiles.

    Parameters
    ----------
    eps_profile  : Array of dielectric constant values over time
    temp_profile : Array of surface temperatures (°C) over time
    tau_profile  : Array of GNSS delay anomalies (ns) over time
    crop_type    : Crop type for weight selection

    Returns
    -------
    fri_series : Array of FRI values ∈ [0, 1]
    """
    return np.array([
        compute_fri(eps, temp, tau, crop_type).fri
        for eps, temp, tau in zip(eps_profile, temp_profile, tau_profile)
    ])


def plot_fri_timeseries(time_hours: np.ndarray,
                         fri_series: np.ndarray,
                         temp_profile: np.ndarray,
                         save_path: str = None):
    """
    Plot the FRI over time with colour-coded risk bands and
    temperature overlay.
    """
    fig, ax1 = plt.subplots(figsize=(12, 5))

    # ── Risk band backgrounds ─────────────────────────────────────────────
    ax1.axhspan(0.00, 0.50, alpha=0.08, color="#4CAF50", label="_safe_band")
    ax1.axhspan(0.50, 0.75, alpha=0.08, color="#FF9800", label="_warn_band")
    ax1.axhspan(0.75, 1.00, alpha=0.08, color="#F44336", label="_danger_band")

    # ── Threshold lines ───────────────────────────────────────────────────
    ax1.axhline(FRI_SAFE_MAX,    color="#FF9800", linestyle="--",
                linewidth=1.2, alpha=0.8)
    ax1.axhline(FRI_WARNING_MAX, color="#F44336", linestyle="--",
                linewidth=1.2, alpha=0.8)

    # ── FRI line ──────────────────────────────────────────────────────────
    ax1.plot(time_hours, fri_series, color="#1A237E", linewidth=2.5,
             label="Frost Risk Index (FRI)", zorder=5)
    ax1.fill_between(time_hours, fri_series, alpha=0.15, color="#3949AB")

    ax1.set_ylabel("Frost Risk Index (FRI)", fontsize=11)
    ax1.set_ylim(0, 1.05)
    ax1.set_xlabel("Time (hours from dusk)", fontsize=11)
    ax1.set_title("Frost Risk Index — Overnight Monitoring", fontsize=13, fontweight="bold")

    # ── Temperature overlay on secondary axis ─────────────────────────────
    ax2 = ax1.twinx()
    ax2.plot(time_hours, temp_profile, color="#EF5350", linewidth=1.5,
             linestyle=":", alpha=0.7, label="Temperature (°C)")
    ax2.axhline(0, color="#B71C1C", linestyle=":", linewidth=1, alpha=0.5)
    ax2.set_ylabel("Temperature (°C)", fontsize=11, color="#EF5350")
    ax2.tick_params(axis="y", labelcolor="#EF5350")

    # ── Legend ────────────────────────────────────────────────────────────
    safe_patch    = mpatches.Patch(color="#4CAF50", alpha=0.4, label="Safe   (FRI < 0.50)")
    warning_patch = mpatches.Patch(color="#FF9800", alpha=0.4, label="Warning (0.50–0.75)")
    danger_patch  = mpatches.Patch(color="#F44336", alpha=0.4, label="Frost Danger (> 0.75)")
    fri_line      = plt.Line2D([0], [0], color="#1A237E", linewidth=2.5, label="FRI")
    temp_line     = plt.Line2D([0], [0], color="#EF5350", linewidth=1.5,
                               linestyle=":", label="Temperature")
    ax1.legend(handles=[fri_line, temp_line, safe_patch, warning_patch, danger_patch],
               fontsize=9, loc="upper left")

    ax1.grid(True, alpha=0.25)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"  Saved → {save_path}")
    plt.show()


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== FRI Model Self-Test ===\n")
    test_cases = [
        (25.0, 10.0, 0.2, "Safe night"),
        (15.0,  4.0, 1.5, "Cooling — approaching risk"),
        ( 8.0,  1.0, 3.0, "High warning"),
        ( 4.5, -1.0, 4.5, "Frost danger"),
        ( 3.5, -3.0, 5.0, "Severe frost"),
    ]
    for eps, temp, tau, desc in test_cases:
        r = compute_fri(eps, temp, tau, crop_type="vegetables")
        print(f"  [{desc:28s}]  FRI = {r.fri:.3f}  →  {r.status}")
