"""
gnss_signal.py
--------------
Simulates GPS L1 direct and ground-reflected GNSS signals.
Computes cross-correlation to extract delay and amplitude shift
caused by changes in soil dielectric properties.

Team: Ctrl+Win | AESS Sustainability Hackathon 2026 | Challenge 2
"""

import numpy as np
import matplotlib.pyplot as plt


# ── Constants ────────────────────────────────────────────────────────────────
GPS_L1_FREQ   = 1575.42e6   # Hz  — GPS L1 carrier frequency
C_PRN_CHIPS   = 1023        # chips per C/A code epoch
CHIP_RATE     = 1.023e6     # chips/sec
CODE_PERIOD   = 1e-3        # seconds (1 ms per PRN epoch)
SAMPLE_RATE   = 10.23e6     # Hz  — 10× chip rate (standard oversampling)


def generate_ca_code(prn_id: int = 1, samples_per_chip: int = 10) -> np.ndarray:
    """
    Generate a simplified GPS C/A PRN code for a given satellite ID.
    Uses a linear feedback shift register (LFSR) approximation.

    Parameters
    ----------
    prn_id         : Satellite PRN number (1–32)
    samples_per_chip: Oversampling factor

    Returns
    -------
    code : Binary (+1/−1) PRN sequence, length = 1023 × samples_per_chip
    """
    np.random.seed(prn_id)                            # deterministic per satellite
    chips = np.random.choice([-1, 1], size=C_PRN_CHIPS)
    code  = np.repeat(chips, samples_per_chip)        # upsample to sample rate
    return code.astype(np.float32)


def simulate_gnss_signals(
    dielectric_constant: float = 25.0,
    snr_db: float = 15.0,
    prn_id: int = 1
) -> dict:
    """
    Simulate the direct and ground-reflected GNSS signals.

    The reflected signal experiences:
      - A time delay proportional to path difference (fixed geometry)
      - An amplitude reduction based on the Fresnel reflection coefficient,
        which depends on the soil dielectric constant ε.
      - A phase shift of π for reflection off a denser medium

    Parameters
    ----------
    dielectric_constant : Soil ε (25 = wet soil, 3–5 = frozen soil)
    snr_db              : Signal-to-noise ratio in dB
    prn_id              : GPS satellite PRN number

    Returns
    -------
    dict with keys: t, direct_signal, reflected_signal, true_delay_samples
    """
    samples_per_chip = 10
    total_samples    = C_PRN_CHIPS * samples_per_chip   # 10 230 samples

    # ── Time vector ───────────────────────────────────────────────────────
    t = np.linspace(0, CODE_PERIOD, total_samples, endpoint=False)

    # ── Generate base PRN code ────────────────────────────────────────────
    prn_code = generate_ca_code(prn_id, samples_per_chip)

    # ── Reflection amplitude from dielectric constant ─────────────────────
    # Simplified Fresnel vertical-polarisation reflection coefficient magnitude
    # R = (ε − 1) / (ε + 1)  [normal incidence approximation]
    reflection_coeff = (dielectric_constant - 1) / (dielectric_constant + 1)

    # ── Path delay: assume ~2 m extra path for reflected signal ───────────
    extra_path_m      = 2.0                               # metres
    delay_sec         = extra_path_m / 3e8               # speed of light
    delay_samples     = int(delay_sec * SAMPLE_RATE)     # ≈ 67 samples

    # ── Build signals ─────────────────────────────────────────────────────
    noise_power  = 10 ** (-snr_db / 10)
    noise_direct = np.random.normal(0, np.sqrt(noise_power), total_samples)
    noise_refl   = np.random.normal(0, np.sqrt(noise_power), total_samples)

    direct_signal    = prn_code + noise_direct

    # Reflected: delayed + attenuated + phase-flipped (π shift)
    reflected_code   = np.roll(prn_code, delay_samples) * (-reflection_coeff)
    reflected_signal = reflected_code + noise_refl

    return {
        "t":                t,
        "direct_signal":    direct_signal,
        "reflected_signal": reflected_signal,
        "true_delay_samples": delay_samples,
        "reflection_coeff":   reflection_coeff,
        "dielectric_constant": dielectric_constant,
    }


def compute_cross_correlation(direct: np.ndarray, reflected: np.ndarray) -> tuple:
    """
    Compute normalised cross-correlation between direct and reflected signals.
    The peak lag gives the estimated propagation delay.
    The peak amplitude relates to the soil reflection coefficient.

    Returns
    -------
    lags       : Array of lag values (samples)
    corr       : Normalised cross-correlation values
    peak_lag   : Estimated delay (samples)
    peak_value : Correlation peak magnitude (proxy for reflection strength)
    """
    n    = len(direct)
    corr = np.correlate(reflected, direct, mode="full")
    corr = corr / (np.std(direct) * np.std(reflected) * n)   # normalise

    lags      = np.arange(-(n - 1), n)
    peak_idx  = np.argmax(np.abs(corr))
    peak_lag  = lags[peak_idx]
    peak_val  = np.abs(corr[peak_idx])

    return lags, corr, peak_lag, peak_val


def plot_correlation(lags: np.ndarray, corr: np.ndarray,
                     peak_lag: int, true_delay: int,
                     dielectric_constant: float,
                     save_path: str = None):
    """Plot the cross-correlation output with annotated peak."""
    # Zoom to ±500 samples around zero for readability
    mask = (lags >= -500) & (lags <= 500)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(lags[mask], np.abs(corr[mask]), color="#2196F3", linewidth=1.5,
            label="|Cross-correlation|")
    ax.axvline(peak_lag,   color="#F44336", linestyle="--", linewidth=1.5,
               label=f"Detected peak lag = {peak_lag} samples")
    ax.axvline(true_delay, color="#4CAF50", linestyle=":",  linewidth=1.5,
               label=f"True delay = {true_delay} samples")

    ax.set_title(f"GNSS Cross-Correlation Output  |  ε = {dielectric_constant:.1f}",
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("Lag (samples)", fontsize=11)
    ax.set_ylabel("Normalised Correlation", fontsize=11)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"  Saved → {save_path}")
    plt.show()


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== GNSS Signal Module Self-Test ===\n")

    for eps, label in [(25.0, "Wet soil"), (10.0, "Damp soil"), (4.0, "Frozen soil")]:
        sig = simulate_gnss_signals(dielectric_constant=eps)
        lags, corr, peak_lag, peak_val = compute_cross_correlation(
            sig["direct_signal"], sig["reflected_signal"]
        )
        print(f"  ε = {eps:5.1f}  ({label:12s})  |  "
              f"Peak lag = {peak_lag:4d} samples  |  "
              f"Reflection coeff = {sig['reflection_coeff']:.3f}  |  "
              f"Corr peak = {peak_val:.4f}")
