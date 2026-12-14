"""Core calculations and plotting for JFET DC Bias & Headroom Analyzer.

Milestone 1: Input validation, Shockley transfer curve, and base plot.
"""

from __future__ import annotations
import numpy as np
import matplotlib.pyplot as plt


def validate_inputs(idss: float, vp: float, vdd: float, rd: float, rs: float) -> None:
    """Validate user input parameters according to engineering constraints.

    Parameters:
        idss (float): Drain saturation current in mA (must be > 0).
        vp (float): Pinch-off voltage in V (must be < 0 for N-channel JFET).
        vdd (float): Supply voltage in V (must be > 0).
        rd (float): Drain resistor in kΩ (must be > 0).
        rs (float): Source resistor in kΩ (must be >= 0).

    Raises:
        ValueError: If any parameter violates physical/engineering bounds.
    """
    if idss <= 0:
        raise ValueError(f"IDSS must be strictly positive (IDSS > 0), got: {idss} mA")
    if vp >= 0:
        raise ValueError(f"VP must be strictly negative for N-channel JFET (VP < 0), got: {vp} V")
    if vdd <= 0:
        raise ValueError(f"VDD must be strictly positive (VDD > 0), got: {vdd} V")
    if rd <= 0:
        raise ValueError(f"RD must be strictly positive (RD > 0), got: {rd} kΩ")
    if rs < 0:
        raise ValueError(f"RS must be non-negative (RS >= 0), got: {rs} kΩ")


def calculate_transfer_curve(
    idss: float, vp: float, num_points: int = 200
) -> tuple[np.ndarray, np.ndarray]:
    """Calculate the Shockley transfer curve points for an N-channel JFET.

    Parameters:
        idss (float): Saturation drain current (mA).
        vp (float): Pinch-off voltage (V).
        num_points (int): Number of points in the curve.

    Returns:
        tuple[np.ndarray, np.ndarray]: (vgs_vals, id_vals) arrays.
    """
    vgs_vals = np.linspace(vp, 0.0, num_points)
    id_vals = idss * (1.0 - (vgs_vals / vp)) ** 2
    return vgs_vals, id_vals


def plot_base_curve(
    vgs_vals: np.ndarray,
    id_vals: np.ndarray,
    vp: float,
    idss: float,
    output_filename: str = "jfet_bias_plot.png",
) -> None:
    """Plot the Shockley transfer characteristic curve and save to file.

    Parameters:
        vgs_vals (np.ndarray): Gate-to-source voltage array in V.
        id_vals (np.ndarray): Drain current array in mA.
        vp (float): Pinch-off voltage in V.
        idss (float): Saturation current in mA.
        output_filename (str): Target filename for exported plot image.
    """
    plt.figure(figsize=(8, 6))
    plt.plot(
        vgs_vals,
        id_vals,
        label=r"Shockley Curve: $I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$",
        color="royalblue",
        linewidth=2,
    )

    # Mark key boundaries: pinch-off (Vp, 0) and zero-bias (0, Idss)
    plt.scatter([vp, 0.0], [0.0, idss], color="darkblue", zorder=5)
    plt.annotate(
        f"$V_P = {vp:g}$ V\n($I_D = 0$ mA)",
        xy=(vp, 0.0),
        xytext=(vp, idss * 0.1),
        arrowprops=dict(arrowstyle="->", color="darkblue"),
        ha="center",
        fontsize=9,
    )
    plt.annotate(
        f"$I_{{DSS}} = {idss:g}$ mA\n($V_{{GS}} = 0$ V)",
        xy=(0.0, idss),
        xytext=(vp * 0.3, idss * 0.95),
        arrowprops=dict(arrowstyle="->", color="darkblue"),
        ha="center",
        fontsize=9,
    )

    plt.title("N-Channel JFET Transfer Characteristic Curve", fontsize=14, fontweight="bold")
    plt.xlabel(r"$V_{GS}$ (Gate-to-Source Voltage, V)", fontsize=11)
    plt.ylabel(r"$I_D$ (Drain Current, mA)", fontsize=11)
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.axhline(0, color="black", linewidth=0.8, alpha=0.7)
    plt.axvline(0, color="black", linewidth=0.8, alpha=0.7)
    plt.legend(loc="upper left", frameon=True)

    plt.tight_layout()
    plt.savefig(output_filename, dpi=150)
    plt.show()
