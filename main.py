"""Main entry point for JFET DC Bias & Headroom Analyzer.

Milestone 2: Prompt CLI inputs, validate, compute transfer curve & Q-point,
calculate DC bias & headroom, assess operating status, and render analysis plot.
"""

from __future__ import annotations
import sys
from src.jfet_calc import (
    validate_inputs,
    calculate_transfer_curve,
    solve_q_point,
    calculate_dc_bias_and_headroom,
    assess_status,
    plot_bias_analysis,
)


def prompt_float(prompt_text: str) -> float:
    """Prompt user for a float value with clean error handling."""
    raw_val = input(prompt_text).strip()
    try:
        return float(raw_val)
    except ValueError:
        raise ValueError(f"'{raw_val}' is not a valid number.")


def main() -> None:
    print("=" * 60)
    print("   N-Channel JFET Self-Bias & Headroom Analyzer")
    print("=" * 60)
    print("Please enter the circuit and device parameters:")

    try:
        idss = prompt_float("  IDSS (mA)                         : ")
        vp = prompt_float("  VP (V, negative for N-channel)    : ")
        vdd = prompt_float("  VDD (V)                           : ")
        rd = prompt_float("  RD (kΩ)                           : ")
        rs = prompt_float("  RS (kΩ)                           : ")

        # Validate engineering constraints
        validate_inputs(idss, vp, vdd, rd, rs)

    except ValueError as err:
        print(f"\n[ERROR] Input validation failed: {err}")
        print("Execution halted. No plot generated.")
        sys.exit(1)

    print("\n[INFO] Inputs validated successfully.")

    # 1. Calculate Shockley transfer curve
    vgs_vals, id_vals = calculate_transfer_curve(idss, vp)

    # 2. Solve operating Q-point
    try:
        vgsq, idq = solve_q_point(idss, vp, rs)
    except RuntimeError as err:
        print(f"\n[ERROR] Solver failed: {err}")
        sys.exit(1)

    # 3. Calculate DC bias and headroom
    bias = calculate_dc_bias_and_headroom(idss, vp, vdd, rd, rs, vgsq, idq)

    # 4. Assess 3-tier status
    status = assess_status(bias["vdsq"], bias["lower_headroom"])

    # 5. Print clean console summary
    print("\n" + "=" * 60)
    print("                 DC BIAS & HEADROOM SUMMARY")
    print("=" * 60)
    print("  Operating Q-Point:")
    print(f"    VGSQ           : {vgsq:10.3f} V")
    print(f"    IDQ            : {idq:10.3f} mA")
    print("\n  DC Node Voltages:")
    print(f"    VSQ            : {bias['vsq']:10.3f} V")
    print(f"    VDQ            : {bias['vdq']:10.3f} V")
    print(f"    VDSQ           : {bias['vdsq']:10.3f} V")
    print("\n  Voltage Headrooms:")
    print(f"    Upper Headroom : {bias['upper_headroom']:10.3f} V  (VDD - VDQ)")
    print(f"    Lower Headroom : {bias['lower_headroom']:10.3f} V  (VDSQ - (VGSQ - VP))")
    print("\n  Operating Status : " + status)
    print("=" * 60)

    # 6. Render and export analysis plot
    print("\n[INFO] Saving plot to 'jfet_bias_plot.png' (dpi=150) and rendering...")
    plot_bias_analysis(
        vgs_vals=vgs_vals,
        id_vals=id_vals,
        vp=vp,
        idss=idss,
        rs=rs,
        vgsq=vgsq,
        idq=idq,
        status=status,
        lower_headroom=bias["lower_headroom"],
        output_filename="jfet_bias_plot.png",
    )
    print("[INFO] Plot complete.")


if __name__ == "__main__":
    main()
