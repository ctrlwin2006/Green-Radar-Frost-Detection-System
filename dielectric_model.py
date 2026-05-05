"""
dielectric_model.py
--------------------
Models the shift in soil dielectric constant (ε) as a function of
soil temperature and moisture content.

As soil water freezes:
  - Liquid water ε ≈ 80  (very high — polar molecule polarisation)
  - Frozen water ε ≈ 3.2 (ice — molecules locked in lattice)
  - Soil mineral ε ≈ 3–7

This sharp drop in ε when water freezes is the physical basis for
our GNSS-reflectometry frost detection approach.

Team: Ctrl+Win | AESS Sustainability Hackathon 2026 | Challenge 2
"""

import numpy as np
import matplotlib.pyplot as plt


# ── Physical constants ────────────────────────────────────────────────────────
EPS_ICE        = 3.2    # dielectric constant of pure ice
EPS_LIQUID     = 80.0   # dielectric constant of liquid water at 0°C
EPS_SOIL_DRY   = 3.5    # dry mineral soil baseline

FROST_THRESHOLD_EPS  = 6.0    # ε < 6 → imminent frost condition
FROST_TEMP_THRESHOLD = 0.0    # °C — physical freezing point


def volumetric_water_content(temperature_c: float,
                              base_moisture: float = 0.30) -> float:
    """
    Estimate the fraction of liquid water in soil at a given temperature.
    Above 0°C  → fully liquid (base moisture fraction).
    Below 0°C  → water progressively freezes; modelled with a sigmoid transition.

    Parameters
    ----------
    temperature_c : Soil surface temperature (°C)
    base_moisture : Volumetric water content at 0°C (m³/m³), default 30%

    Returns
    -------
    liquid_fraction : Fraction of water still in liquid phase [0, 1]
    """
    if temperature_c >= 0:
        return base_moisture

    # Sigmoid freeze curve — steeper near 0°C, asymptotes to ~5% residual
    freeze_rate    = 1.5    # controls transition steepness
    liquid_frac    = base_moisture * (0.05 + 0.95 / (1 + np.exp(-freeze_rate * temperature_c)))
    return float(np.clip(liquid_frac, 0.0, base_moisture))


def compute_dielectric_constant(temperature_c: float,
                                 base_moisture: float = 0.30) -> float:
    """
    Compute the effective soil dielectric constant using a simplified
    mixing model (Topp's empirical model approximation):

        ε_eff = ε_dry + θ_liquid · ε_water + θ_ice · ε_ice

    where θ_liquid and θ_ice are volumetric fractions.

    Parameters
    ----------
    temperature_c : Soil surface temperature (°C)
    base_moisture : Volumetric water content at 0°C

    Returns
    -------
    epsilon_eff : Effective dielectric constant of the soil mixture
    """
    theta_liquid = volumetric_water_content(temperature_c, base_moisture)
    theta_ice    = base_moisture - theta_liquid    # frozen fraction

    eps_eff = (EPS_SOIL_DRY
               + theta_liquid * EPS_LIQUID
               + theta_ice    * EPS_ICE)
    return float(eps_eff)


def simulate_dielectric_over_night(
    temp_profile: np.ndarray,
    base_moisture: float = 0.30
) -> np.ndarray:
    """
    Compute ε for each temperature sample in an overnight profile.

    Parameters
    ----------
    temp_profile  : Array of soil temperatures (°C) over time
    base_moisture : Soil moisture content

    Returns
    -------
    eps_profile : Array of dielectric constant values
    """
    return np.array([compute_dielectric_constant(T, base_moisture)
                     for T in temp_profile])


def detect_frost_from_epsilon(eps_profile: np.ndarray,
                               threshold: float = FROST_THRESHOLD_EPS) -> np.ndarray:
    """
    Apply threshold detection: returns a boolean array where True
    indicates a frost condition (ε below threshold).

    Parameters
    ----------
    eps_profile : Time series of dielectric constant values
    threshold   : ε value below which frost is flagged

    Returns
    -------
    frost_flags : Boolean array (True = frost detected)
    """
    return eps_profile < threshold


def plot_dielectric_profile(time_hours: np.ndarray,
                             temp_profile: np.ndarray,
                             eps_profile: np.ndarray,
                             frost_flags: np.ndarray,
                             save_path: str = None):
    """
    Plot temperature and dielectric constant profiles side-by-side,
    with frost detection regions highlighted.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

    # ── Temperature plot ──────────────────────────────────────────────────
    ax1.plot(time_hours, temp_profile, color="#FF7043", linewidth=2,
             label="Soil Temperature (°C)")
    ax1.axhline(0, color="#B71C1C", linestyle="--", linewidth=1,
                label="Freezing point (0°C)")
    ax1.fill_between(time_hours, temp_profile, 0,
                     where=(temp_profile < 0), alpha=0.15,
                     color="#F44336", label="Sub-zero region")
    ax1.set_ylabel("Temperature (°C)", fontsize=11)
    ax1.set_title("Overnight Soil Temperature Profile", fontsize=13, fontweight="bold")
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)

    # ── Dielectric constant plot ──────────────────────────────────────────
    ax2.plot(time_hours, eps_profile, color="#1E88E5", linewidth=2,
             label="Soil Dielectric Constant (ε)")
    ax2.axhline(FROST_THRESHOLD_EPS, color="#E53935", linestyle="--", linewidth=1.5,
                label=f"Frost threshold (ε = {FROST_THRESHOLD_EPS})")
    ax2.fill_between(time_hours, eps_profile, FROST_THRESHOLD_EPS,
                     where=frost_flags, alpha=0.2,
                     color="#F44336", label="Frost detected")
    ax2.set_ylabel("Dielectric Constant ε", fontsize=11)
    ax2.set_xlabel("Time (hours from dusk)", fontsize=11)
    ax2.set_title("Soil Dielectric Constant — Frost Detection", fontsize=13, fontweight="bold")
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"  Saved → {save_path}")
    plt.show()


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== Dielectric Model Self-Test ===\n")
    for T in [10, 5, 2, 0, -1, -3, -5]:
        eps = compute_dielectric_constant(T)
        flag = "⚠ FROST" if eps < FROST_THRESHOLD_EPS else "  safe "
        print(f"  T = {T:+5.1f}°C  →  ε = {eps:.2f}  [{flag}]")
