"""Main entry point for JFET DC Bias & Headroom Analyzer.

Milestone 1: Prompt CLI inputs, validate, compute transfer curve, and render plot.
"""

from __future__ import annotations
import sys
from src.jfet_calc import (
    validate_inputs,
    calculate_transfer_curve,
    plot_base_curve,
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
    print("   N-Channel JFET Analyzer (Milestone 1: Transfer Curve)")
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
    print(f"       IDSS = {idss:.3f} mA, VP = {vp:.3f} V")
    print(f"       VDD = {vdd:.3f} V, RD = {rd:.3f} kΩ, RS = {rs:.3f} kΩ")

    # Milestone 1: Calculate Shockley transfer curve
    print("[INFO] Computing Shockley transfer curve...")
    vgs_vals, id_vals = calculate_transfer_curve(idss, vp)

    # Plot base curve and export to PNG
    print("[INFO] Generating base transfer curve plot...")
    plot_base_curve(vgs_vals, id_vals, vp, idss, output_filename="jfet_bias_plot.png")
    print("[INFO] Plot saved to 'jfet_bias_plot.png' and displayed.")


if __name__ == "__main__":
    main()
