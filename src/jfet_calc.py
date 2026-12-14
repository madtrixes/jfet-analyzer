"""Core calculations and plotting for JFET DC Bias & Headroom Analyzer.

Milestone 1 & 2:
- Input validation
- Shockley transfer curve calculation
- Self-bias and zero-bias Q-point solver (with physical root filtering)
- DC node voltages & voltage headroom calculations
- 3-tier operating status assessment
- Comprehensive Matplotlib visualization & PNG export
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


def solve_q_point(idss: float, vp: float, rs: float) -> tuple[float, float]:
    """Solve for the operating Q-point (VGSQ, IDQ).

    Handles:
    - rs == 0: Zero-bias mode where VGSQ = 0.0 V, IDQ = IDSS.
    - rs > 0: Self-bias quadratic equation root selection with physical filtering:
              VP - 1e-9 <= VGSQ <= 1e-9 and -1e-9 <= IDQ <= IDSS + 1e-9.

    Parameters:
        idss (float): Saturation drain current (mA).
        vp (float): Pinch-off voltage (V).
        rs (float): Source resistance (kΩ).

    Returns:
        tuple[float, float]: (vgsq, idq) in (V, mA).

    Raises:
        RuntimeError: If no valid physical root is found.
    """
    if rs == 0.0:
        return 0.0, float(idss)

    # Quadratic equation: A * ID^2 + B * ID + C = 0
    # derived from ID = IDSS * (1 + ID * RS / VP)^2
    a = (idss * (rs**2)) / (vp**2)
    b = ((2.0 * idss * rs) / vp) - 1.0
    c = float(idss)

    discriminant = b**2 - 4.0 * a * c
    if discriminant < 0.0:
        raise RuntimeError("Negative discriminant encountered in Q-point quadratic solver.")

    sqrt_disc = np.sqrt(discriminant)
    candidate_roots = [
        (-b - sqrt_disc) / (2.0 * a),
        (-b + sqrt_disc) / (2.0 * a),
    ]

    tol = 1e-9
    for r in candidate_roots:
        vg = -r * rs
        if (vp - tol <= vg <= tol) and (-tol <= r <= idss + tol):
            # Clamp to exact valid physical boundaries to avoid slight float overflow
            vgsq = float(np.clip(vg, vp, 0.0))
            idq = float(np.clip(r, 0.0, idss))
            return vgsq, idq

    raise RuntimeError("No physical Q-point root found satisfying JFET saturation model.")


def calculate_dc_bias_and_headroom(
    idss: float,
    vp: float,
    vdd: float,
    rd: float,
    rs: float,
    vgsq: float,
    idq: float,
) -> dict[str, float]:
    """Compute DC node voltages and upper/lower voltage headroom.

    Parameters:
        idss (float): Saturation current (mA).
        vp (float): Pinch-off voltage (V).
        vdd (float): Supply voltage (V).
        rd (float): Drain resistance (kΩ).
        rs (float): Source resistance (kΩ).
        vgsq (float): Gate-to-source voltage at Q-point (V).
        idq (float): Drain current at Q-point (mA).

    Returns:
        dict[str, float]: Calculated voltages and headroom values.
    """
    vsq = idq * rs
    vdq = vdd - (idq * rd)
    vdsq = vdq - vsq
    upper_headroom = vdd - vdq
    lower_headroom = vdsq - (vgsq - vp)

    return {
        "vsq": float(vsq),
        "vdq": float(vdq),
        "vdsq": float(vdsq),
        "upper_headroom": float(upper_headroom),
        "lower_headroom": float(lower_headroom),
    }


def assess_status(vdsq: float, lower_headroom: float) -> str:
    """Assess 3-tier operating status of the JFET circuit.

    Parameters:
        vdsq (float): Drain-to-source voltage (V).
        lower_headroom (float): Lower voltage headroom (V).

    Returns:
        str: 'CRITICAL (UNPHYSICAL)', 'WARNING (OHMIC REGION)', or 'SATURATION (SAFE)'.
    """
    if vdsq <= 0.0:
        return "CRITICAL (UNPHYSICAL)"
    elif lower_headroom < 0.0:
        return "WARNING (OHMIC REGION)"
    else:
        return "SATURATION (SAFE)"


def plot_base_curve(
    vgs_vals: np.ndarray,
    id_vals: np.ndarray,
    vp: float,
    idss: float,
    output_filename: str = "jfet_bias_plot.png",
) -> None:
    """Plot the base Shockley transfer characteristic curve and save to file."""
    plt.figure(figsize=(8, 6))
    plt.plot(
        vgs_vals,
        id_vals,
        label=r"Shockley Curve: $I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$",
        color="royalblue",
        linewidth=2,
    )
    plt.scatter([vp, 0.0], [0.0, idss], color="darkblue", zorder=5)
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


def plot_bias_analysis(
    vgs_vals: np.ndarray,
    id_vals: np.ndarray,
    vp: float,
    idss: float,
    rs: float,
    vgsq: float,
    idq: float,
    status: str,
    lower_headroom: float,
    output_filename: str = "jfet_bias_plot.png",
) -> None:
    """Plot Shockley transfer curve, load line, Q-point marker, and status annotations.

    Parameters:
        vgs_vals (np.ndarray): Gate-to-source voltage array in V.
        id_vals (np.ndarray): Drain current array in mA.
        vp (float): Pinch-off voltage in V.
        idss (float): Saturation current in mA.
        rs (float): Source resistance in kΩ.
        vgsq (float): Operating gate-to-source voltage in V.
        idq (float): Operating drain current in mA.
        status (str): 3-tier operating status string.
        lower_headroom (float): Lower headroom in V.
        output_filename (str): Output PNG file path (dpi=150).
    """
    plt.figure(figsize=(9, 6.5))

    # 1. Shockley Transfer Curve
    plt.plot(
        vgs_vals,
        id_vals,
        label=r"Shockley Curve: $I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$",
        color="royalblue",
        linewidth=2,
        zorder=3,
    )

    # 2. Self-Bias Load Line / Zero-Bias Line
    if rs > 0.0:
        # Load line: ID = -VGS / RS
        vgs_ll = np.linspace(vp, 0.0, 200)
        id_ll = -vgs_ll / rs
        plt.plot(
            vgs_ll,
            id_ll,
            label=rf"Self-Bias Load Line: $I_D = -V_{{GS}} / R_S$ ($R_S = {rs:g}\ \mathrm{{k\Omega}}$)",
            color="crimson",
            linestyle="--",
            linewidth=1.8,
            zorder=4,
        )
    else:
        plt.axvline(
            0.0,
            color="crimson",
            linestyle="--",
            linewidth=1.8,
            label=r"Zero-Bias Line: $V_{GS} = 0$ V ($R_S = 0\ \mathrm{k\Omega}$)",
            zorder=4,
        )

    # 3. Highlight Q-Point Marker & Reference Lines
    plt.scatter([vgsq], [idq], color="red", s=100, zorder=6, label=f"Q-Point: ({vgsq:.2f} V, {idq:.2f} mA)")
    plt.plot([vgsq, vgsq], [0, idq], color="gray", linestyle=":", linewidth=1.2, alpha=0.8, zorder=2)
    plt.plot([vp * 1.2, vgsq], [idq, idq], color="gray", linestyle=":", linewidth=1.2, alpha=0.8, zorder=2)

    plt.annotate(
        f"Q ({vgsq:.2f} V, {idq:.2f} mA)",
        xy=(vgsq, idq),
        xytext=(vgsq + 0.15 * abs(vp), min(idq + 0.08 * idss, idss * 1.05)),
        arrowprops=dict(arrowstyle="->", color="darkred", lw=1.5),
        fontsize=10,
        fontweight="bold",
        color="darkred",
        zorder=7,
    )

    # Axis and Boundary Styling
    plt.title("N-Channel JFET Self-Bias & Headroom Analysis", fontsize=14, fontweight="bold")
    plt.xlabel(r"$V_{GS}$ (Gate-to-Source Voltage, V)", fontsize=11)
    plt.ylabel(r"$I_D$ (Drain Current, mA)", fontsize=11)
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.axhline(0, color="black", linewidth=0.8, alpha=0.7)
    plt.axvline(0, color="black", linewidth=0.8, alpha=0.7)

    # Compute appropriate view limits
    x_min = vp * 1.15
    x_max = max(0.5, abs(vp) * 0.15)
    y_max = idss * 1.2
    plt.xlim(x_min, x_max)
    plt.ylim(-0.5, y_max)

    # 4. Status Warning / Information Box
    if status == "CRITICAL (UNPHYSICAL)":
        box_text = (
            f"STATUS: {status}\n"
            f"VDSQ <= 0 V (Invalid DC operating point)\n"
            f"Lower Headroom: {lower_headroom:.2f} V"
        )
        bbox_style = dict(boxstyle="round,pad=0.6", facecolor="#ffcccc", edgecolor="red", linewidth=2.0)
        plt.gca().text(
            0.04, 0.25, box_text,
            transform=plt.gca().transAxes,
            fontsize=10, fontweight="bold", color="darkred",
            bbox=bbox_style, zorder=8,
        )
    elif status == "WARNING (OHMIC REGION)":
        box_text = (
            f"STATUS: {status}\n"
            f"Operating in Triode/Ohmic Region!\n"
            f"Lower Headroom Deficit: {lower_headroom:.2f} V"
        )
        bbox_style = dict(boxstyle="round,pad=0.6", facecolor="#fff3cd", edgecolor="#ff9900", linewidth=2.0)
        plt.gca().text(
            0.04, 0.25, box_text,
            transform=plt.gca().transAxes,
            fontsize=10, fontweight="bold", color="#856404",
            bbox=bbox_style, zorder=8,
        )
    else:
        box_text = (
            f"STATUS: {status}\n"
            f"Lower Headroom: +{lower_headroom:.2f} V"
        )
        bbox_style = dict(boxstyle="round,pad=0.6", facecolor="#d4edda", edgecolor="#28a745", linewidth=1.5)
        plt.gca().text(
            0.04, 0.25, box_text,
            transform=plt.gca().transAxes,
            fontsize=10, fontweight="bold", color="#155724",
            bbox=bbox_style, zorder=8,
        )

    plt.legend(loc="upper right", frameon=True)
    plt.tight_layout()

    # Save figure before displaying
    plt.savefig(output_filename, dpi=150)
    plt.show()
