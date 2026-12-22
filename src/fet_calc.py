"""Lab 06: FET Bias & Q-Point Analyzer (N-Channel JFET, d-MOSFET, e-MOSFET).

Supports 9 DC bias topologies across 3 FET device families:
- JFET: Fixed (EE01), Self (EE02), Voltage-Divider (EE03)
- d-MOSFET: Fixed (EE04), Self (EE05), Voltage-Divider (EE06)
- e-MOSFET: Fixed (EE07), Voltage-Divider (EE08), Drain-to-Gate Feedback (EE09)

Provides:
- Exact quadratic solving with physical root filtering
- DC operating voltages, saturation pinch-off criteria, and voltage headroom
- 6-tier operating status classification
- Step-by-step pedagogical equations
- JSON-serializable transfer, bias, and load-line curve arrays
"""

from __future__ import annotations
import math
from typing import Any


SUPPORTED_TOPOLOGIES: dict[str, list[str]] = {
    "jfet": ["fixed", "self", "divider"],
    "dmosfet": ["fixed", "self", "divider"],
    "emosfet": ["fixed", "divider", "feedback"],
}

REFERENCE_PRESETS: dict[str, dict[str, Any]] = {
    "EE01": {
        "case_id": "EE01",
        "name": "JFET Fixed Bias",
        "device": "jfet",
        "bias": "fixed",
        "params": {"vdd": 15.0, "rd": 1.0, "rs": 0.0, "idss": 8.0, "vp": -4.0, "vg": -1.0},
    },
    "EE02": {
        "case_id": "EE02",
        "name": "JFET Self Bias",
        "device": "jfet",
        "bias": "self",
        "params": {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
    },
    "EE03": {
        "case_id": "EE03",
        "name": "JFET Voltage-Divider Bias",
        "device": "jfet",
        "bias": "divider",
        "params": {"vdd": 15.0, "rd": 1.0, "rs": 1.0, "idss": 8.0, "vp": -4.0, "r1": 400.0, "r2": 100.0},
    },
    "EE04": {
        "case_id": "EE04",
        "name": "d-MOSFET Fixed Bias",
        "device": "dmosfet",
        "bias": "fixed",
        "params": {"vdd": 15.0, "rd": 0.5, "rs": 0.0, "idss": 8.0, "vp": -4.0, "vg": 1.0},
    },
    "EE05": {
        "case_id": "EE05",
        "name": "d-MOSFET Self Bias",
        "device": "dmosfet",
        "bias": "self",
        "params": {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
    },
    "EE06": {
        "case_id": "EE06",
        "name": "d-MOSFET Voltage-Divider Bias",
        "device": "dmosfet",
        "bias": "divider",
        "params": {"vdd": 15.0, "rd": 0.5, "rs": 0.2, "idss": 8.0, "vp": -4.0, "r1": 400.0, "r2": 100.0},
    },
    "EE07": {
        "case_id": "EE07",
        "name": "e-MOSFET Fixed Bias",
        "device": "emosfet",
        "bias": "fixed",
        "params": {"vdd": 15.0, "rd": 2.0, "rs": 0.0, "vt": 2.0, "k": 1.0, "vg": 4.0},
    },
    "EE08": {
        "case_id": "EE08",
        "name": "e-MOSFET Voltage-Divider Bias",
        "device": "emosfet",
        "bias": "divider",
        "params": {"vdd": 15.0, "rd": 2.0, "rs": 0.5, "vt": 2.0, "k": 0.5, "r1": 200.0, "r2": 100.0},
    },
    "EE09": {
        "case_id": "EE09",
        "name": "e-MOSFET Feedback Bias",
        "device": "emosfet",
        "bias": "feedback",
        "params": {"vdd": 12.0, "rd": 2.0, "rs": 0.0, "vt": 2.0, "k": 1.0},
    },
}

TOL = 1e-9


def validate_fet_inputs(device: str, bias: str, params: dict[str, Any]) -> None:
    """Validate FET circuit parameters according to device physical constraints.

    Raises:
        ValueError: If any parameter violates physical/engineering bounds.
    """
    dev = device.lower()
    top = bias.lower()

    if dev not in SUPPORTED_TOPOLOGIES:
        raise ValueError(f"Unsupported FET device '{device}'. Choose from {list(SUPPORTED_TOPOLOGIES.keys())}.")

    if top not in SUPPORTED_TOPOLOGIES[dev]:
        raise ValueError(
            f"Unsupported bias topology '{bias}' for device '{device}'. Supported: {SUPPORTED_TOPOLOGIES[dev]}."
        )

    # General rail and resistor checks
    for key in ("vdd", "rd"):
        if key not in params:
            raise ValueError(f"Missing required parameter '{key.upper()}'.")
        val = float(params[key])
        if val <= 0:
            raise ValueError(f"{key.upper()} must be strictly positive (> 0), got: {val}")

    rs = float(params.get("rs", 0.0))
    if rs < 0:
        raise ValueError(f"RS must be non-negative (>= 0), got: {rs} kΩ")

    # Voltage divider specific
    if top == "divider":
        for key in ("r1", "r2"):
            if key not in params:
                raise ValueError(f"Divider bias requires '{key.upper()}'.")
            val = float(params[key])
            if val <= 0:
                raise ValueError(f"{key.upper()} must be strictly positive (> 0), got: {val} kΩ")

    # Fixed bias specific
    if top == "fixed":
        if "vg" not in params:
            raise ValueError("Fixed bias requires gate voltage 'VG'.")

    # Device model parameters
    if dev in ("jfet", "dmosfet"):
        if "idss" not in params:
            raise ValueError(f"{dev.upper()} requires saturation current 'IDSS'.")
        idss = float(params["idss"])
        if idss <= 0:
            raise ValueError(f"IDSS must be strictly positive (> 0), got: {idss} mA")

        if "vp" not in params:
            raise ValueError(f"{dev.upper()} requires pinch-off voltage 'VP'.")
        vp = float(params["vp"])
        if vp >= 0:
            raise ValueError(f"VP must be strictly negative (< 0) for N-channel FET, got: {vp} V")

    elif dev == "emosfet":
        if "vt" not in params:
            raise ValueError("e-MOSFET requires threshold voltage 'VT'.")
        vt = float(params["vt"])
        if vt <= 0:
            raise ValueError(f"VT must be strictly positive (> 0) for N-channel e-MOSFET, got: {vt} V")

        if "k" not in params:
            raise ValueError("e-MOSFET requires conduction parameter 'K'.")
        k = float(params["k"])
        if k <= 0:
            raise ValueError(f"K must be strictly positive (> 0), got: {k} mA/V²")


def _solve_quadratic(a: float, b: float, c: float) -> tuple[float, float, float]:
    """Solve A * x^2 + B * x + C = 0 with high numerical stability (Muller/Citardauq formula)."""
    disc = b**2 - 4.0 * a * c
    if disc < 0:
        if disc > -1e-12:
            disc = 0.0
        else:
            raise RuntimeError(f"Negative discriminant in quadratic solver: disc={disc:.6e}")

    sqrt_disc = math.sqrt(max(0.0, disc))
    # Numerically stable quadratic root formula
    sign_b = 1.0 if b >= 0 else -1.0
    q = -0.5 * (b + sign_b * sqrt_disc)
    if abs(q) < 1e-15:
        # Both roots close to zero or linear degeneracy
        r1 = 0.0
        r2 = -b / a if abs(a) > 1e-15 else 0.0
    else:
        r1 = q / a
        r2 = c / q
    return r1, r2, disc


def _generate_curves(
    device: str,
    bias: str,
    params: dict[str, Any],
    vgsq: float,
    idq: float,
    vg: float,
) -> dict[str, dict[str, list[float]]]:
    """Generate high-resolution, JSON-serializable transfer, bias, and load-line curves."""
    dev = device.lower()
    top = bias.lower()
    vdd = float(params["vdd"])
    rd = float(params["rd"])
    rs = float(params.get("rs", 0.0))

    # --- 1. Transfer Curve ---
    num_pts = 101
    if dev in ("jfet", "dmosfet"):
        idss = float(params["idss"])
        vp = float(params["vp"])
        if dev == "jfet":
            vgs_max = max(0.5, vgsq + 0.5) if vgsq > 0 else 0.0
        else:  # dmosfet
            vgs_max = max(2.0, vgsq + 1.0)
        vgs_min = vp - 1.0

        step = (vgs_max - vgs_min) / (num_pts - 1)
        transfer_vgs = [vgs_min + i * step for i in range(num_pts)]
        transfer_id = [
            0.0 if v <= vp else float(idss * ((1.0 - (v / vp)) ** 2))
            for v in transfer_vgs
        ]
    else:  # emosfet
        vt = float(params["vt"])
        k = float(params["k"])
        vgs_min = 0.0
        vgs_max = max(vt + 3.0, vgsq + 2.0, 5.0)

        step = (vgs_max - vgs_min) / (num_pts - 1)
        transfer_vgs = [vgs_min + i * step for i in range(num_pts)]
        transfer_id = [
            0.0 if v <= vt else float(k * ((v - vt) ** 2))
            for v in transfer_vgs
        ]

    # --- 2. Bias Curve ---
    id_max = max(idq * 1.5, max(transfer_id) if transfer_id else 10.0, 2.0)
    if top == "feedback":
        rtot = rd + rs
        id_step = id_max / (num_pts - 1)
        bias_id = [i * id_step for i in range(num_pts)]
        bias_vgs = [float(vdd - i_val * rtot) for i_val in bias_id]
    elif rs == 0.0:
        # Vertical bias line at VGS = VG
        bias_vgs = [float(vg), float(vg)]
        bias_id = [0.0, float(id_max)]
    else:
        id_step = id_max / (num_pts - 1)
        bias_id = [i * id_step for i in range(num_pts)]
        bias_vgs = [float(vg - i_val * rs) for i_val in bias_id]

    # --- 3. DC Load Line ---
    rdc = rd + rs
    vds_step = vdd / (num_pts - 1)
    load_vds = [i * vds_step for i in range(num_pts)]
    load_id = [float((vdd - v) / rdc) for v in load_vds]

    return {
        "transfer": {"vgs": [float(round(v, 6)) for v in transfer_vgs], "id": [float(round(i, 6)) for i in transfer_id]},
        "bias": {"vgs": [float(round(v, 6)) for v in bias_vgs], "id": [float(round(i, 6)) for i in bias_id]},
        "load_line": {"vds": [float(round(v, 6)) for v in load_vds], "id": [float(round(i, 6)) for i in load_id]},
    }


def analyze_fet(device: str, bias: str, params: dict[str, Any]) -> dict[str, Any]:
    """Analyze DC operating point and voltage headroom for any supported FET topology.

    Parameters:
        device (str): FET family: 'jfet', 'dmosfet', 'emosfet'.
        bias (str): DC bias circuit: 'fixed', 'self', 'divider', 'feedback'.
        params (dict): Circuit parameters (VDD, RD, RS, and model/bias specifics).

    Returns:
        dict: Standardized, fully JSON-serializable DC analysis dictionary.
    """
    dev = device.lower().strip()
    top = bias.lower().strip()
    case_id = str(params.get("case_id", "CUSTOM"))

    # Fallback structure for invalid inputs
    def _invalid_result(msg: str) -> dict[str, Any]:
        return {
            "case_id": case_id,
            "device": dev,
            "bias": top,
            "status": "INVALID_INPUT",
            "message": msg,
            "valid_model": False,
            "vgsq": 0.0,
            "idq": 0.0,
            "vg": 0.0,
            "vs": 0.0,
            "vd": 0.0,
            "vdsq": 0.0,
            "upper_headroom": 0.0,
            "lower_headroom": 0.0,
            "vds_sat": 0.0,
            "equations": [f"Input Validation Error: {msg}"],
            "curves": {
                "transfer": {"vgs": [], "id": []},
                "bias": {"vgs": [], "id": []},
                "load_line": {"vds": [], "id": []},
            },
        }

    # Validate parameters
    try:
        validate_fet_inputs(dev, top, params)
    except (ValueError, KeyError, TypeError) as err:
        return _invalid_result(str(err))

    vdd = float(params["vdd"])
    rd = float(params["rd"])
    rs = float(params.get("rs", 0.0))

    equations: list[str] = [
        f"Circuit Configuration: Device = {dev.upper()}, Bias Topology = {top.upper()}",
        f"Passive Components: VDD = {vdd:.3f} V, RD = {rd:.3f} kΩ, RS = {rs:.3f} kΩ",
    ]

    # Calculate VG
    if top == "fixed":
        vg = float(params["vg"])
        equations.append(f"Fixed Gate Voltage: VG = {vg:.3f} V")
    elif top == "self":
        vg = 0.0
        equations.append("Self-Bias Gate Voltage: VG = 0.000 V")
    elif top == "divider":
        r1 = float(params["r1"])
        r2 = float(params["r2"])
        vg = float(vdd * r2 / (r1 + r2))
        equations.append(
            f"Thevenin Gate Voltage: VG = VDD * R2 / (R1 + R2) = {vdd:.3f} * {r2:.3f} / ({r1:.3f} + {r2:.3f}) = {vg:.3f} V"
        )
    elif top == "feedback":
        vg = 0.0  # Determined along with VD later
        equations.append("Drain-to-Gate Feedback: VG = VD = VDD - ID * RD")

    # Q-Point Solving
    is_cutoff = False
    vgsq = 0.0
    idq = 0.0

    if dev in ("jfet", "dmosfet"):
        idss = float(params["idss"])
        vp = float(params["vp"])
        equations.append(
            f"Shockley Transfer Model: ID = IDSS * (1 - VGS / VP)^2 [IDSS = {idss:.3f} mA, VP = {vp:.3f} V]"
        )

        if rs == 0.0:
            vgsq = vg
            equations.append(f"Source Resistor RS = 0 kΩ: VGS = VG = {vgsq:.3f} V")
            if vgsq <= vp + TOL:
                is_cutoff = True
                idq = 0.0
                equations.append(f"Cutoff Condition Met: VGS ({vgsq:.3f} V) <= VP ({vp:.3f} V) => IDQ = 0.000 mA")
            else:
                idq = float(idss * ((1.0 - (vgsq / vp)) ** 2))
                equations.append(
                    f"Direct Shockley Evaluation: IDQ = {idss:.3f} * (1 - {vgsq:.3f} / {vp:.3f})^2 = {idq:.4f} mA"
                )
        else:
            # RS > 0: Solve quadratic in ID
            # ID = IDSS * (1 - (VG - ID * RS) / VP)^2
            alpha = 1.0 - (vg / vp)
            beta = rs / vp
            a = idss * (beta**2)
            b = 2.0 * idss * alpha * beta - 1.0
            c = idss * (alpha**2)

            equations.append(
                f"Quadratic Form: A * ID^2 + B * ID + C = 0 where A = {a:.6f}, B = {b:.6f}, C = {c:.6f}"
            )

            try:
                r1, r2, disc = _solve_quadratic(a, b, c)
            except RuntimeError as e:
                return _invalid_result(str(e))

            equations.append(f"Discriminant: Δ = B^2 - 4*A*C = {disc:.6f}")

            # Evaluate both roots
            roots = [r1, r2]
            valid_candidates: list[tuple[float, float, str]] = []

            for idx, r in enumerate(roots, 1):
                vgs_cand = vg - r * rs
                # Physical condition: r >= -TOL and vgs_cand >= vp - TOL
                if r >= -TOL and vgs_cand >= vp - TOL:
                    valid_candidates.append(
                        (r, vgs_cand, f"Root {idx}: ID = {r:.4f} mA, VGS = {vgs_cand:.4f} V (PHYSICALLY VALID: VGS >= VP)")
                    )
                else:
                    reason = "VGS < VP (unphysical Shockley branch)" if vgs_cand < vp - TOL else "ID < 0 (unphysical)"
                    equations.append(
                        f"Root {idx}: ID = {r:.4f} mA, VGS = {vgs_cand:.4f} V (REJECTED: {reason})"
                    )

            if not valid_candidates:
                # No physical root => device cutoff
                is_cutoff = True
                idq = 0.0
                vgsq = vg
                equations.append("No quadratic root satisfies physical bounds => Device in CUTOFF (IDQ = 0 mA)")
            else:
                # Select the valid candidate (there is exactly one)
                chosen = valid_candidates[0]
                idq = max(0.0, float(chosen[0]))
                vgsq = float(chosen[1])
                equations.append(f"Selected Solution: {chosen[2]}")

    elif dev == "emosfet":
        vt = float(params["vt"])
        k = float(params["k"])
        equations.append(f"Square-Law Conduction Model: ID = K * (VGS - VT)^2 [K = {k:.3f} mA/V², VT = {vt:.3f} V]")

        if top == "feedback":
            rtot = rd + rs
            equations.append(
                f"Drain-Feedback Gate Relation: VGS = VDD - ID * (RD + RS) = {vdd:.3f} - ID * {rtot:.3f}"
            )
            if vdd <= vt + TOL:
                is_cutoff = True
                idq = 0.0
                vgsq = vdd
                vg = vdd
                equations.append(f"Cutoff Condition Met: VDD ({vdd:.3f} V) <= VT ({vt:.3f} V) => IDQ = 0.000 mA")
            else:
                # ID = K * ((VDD - VT) - ID * rtot)^2
                delta = vdd - vt
                a = k * (rtot**2)
                b = -(2.0 * k * rtot * delta + 1.0)
                c = k * (delta**2)

                equations.append(
                    f"Quadratic Form: A * ID^2 + B * ID + C = 0 where A = {a:.6f}, B = {b:.6f}, C = {c:.6f}"
                )
                try:
                    r1, r2, disc = _solve_quadratic(a, b, c)
                except RuntimeError as e:
                    return _invalid_result(str(e))

                equations.append(f"Discriminant: Δ = B^2 - 4*A*C = {disc:.6f}")

                valid_candidates = []
                for idx, r in enumerate([r1, r2], 1):
                    vgs_cand = vdd - r * rtot
                    if r >= -TOL and vgs_cand >= vt - TOL:
                        valid_candidates.append(
                            (r, vgs_cand, f"Root {idx}: ID = {r:.4f} mA, VGS = {vgs_cand:.4f} V (PHYSICALLY VALID: VGS >= VT)")
                        )
                    else:
                        reason = "VGS < VT (below threshold)" if vgs_cand < vt - TOL else "ID < 0 (unphysical)"
                        equations.append(f"Root {idx}: ID = {r:.4f} mA, VGS = {vgs_cand:.4f} V (REJECTED: {reason})")

                if not valid_candidates:
                    is_cutoff = True
                    idq = 0.0
                    vgsq = vdd
                    vg = vdd
                else:
                    chosen = valid_candidates[0]
                    idq = max(0.0, float(chosen[0]))
                    vgsq = float(chosen[1])
                    equations.append(f"Selected Solution: {chosen[2]}")
                    vg = vgsq + idq * rs  # VG = VD = VGS + VS

        else:  # fixed or divider
            if vg <= vt + TOL:
                is_cutoff = True
                idq = 0.0
                vgsq = vg
                equations.append(f"Cutoff Condition Met: VG ({vg:.3f} V) <= VT ({vt:.3f} V) => IDQ = 0.000 mA")
            elif rs == 0.0:
                vgsq = vg
                idq = float(k * ((vgsq - vt) ** 2))
                equations.append(f"Source Resistor RS = 0 kΩ: VGS = VG = {vgsq:.3f} V")
                equations.append(
                    f"Direct Square-Law Evaluation: IDQ = {k:.3f} * ({vgsq:.3f} - {vt:.3f})^2 = {idq:.4f} mA"
                )
            else:
                # RS > 0
                delta = vg - vt
                a = k * (rs**2)
                b = -(2.0 * k * rs * delta + 1.0)
                c = k * (delta**2)

                equations.append(
                    f"Quadratic Form: A * ID^2 + B * ID + C = 0 where A = {a:.6f}, B = {b:.6f}, C = {c:.6f}"
                )
                try:
                    r1, r2, disc = _solve_quadratic(a, b, c)
                except RuntimeError as e:
                    return _invalid_result(str(e))

                equations.append(f"Discriminant: Δ = B^2 - 4*A*C = {disc:.6f}")

                valid_candidates = []
                for idx, r in enumerate([r1, r2], 1):
                    vgs_cand = vg - r * rs
                    if r >= -TOL and vgs_cand >= vt - TOL:
                        valid_candidates.append(
                            (r, vgs_cand, f"Root {idx}: ID = {r:.4f} mA, VGS = {vgs_cand:.4f} V (PHYSICALLY VALID: VGS >= VT)")
                        )
                    else:
                        reason = "VGS < VT (below threshold)" if vgs_cand < vt - TOL else "ID < 0 (unphysical)"
                        equations.append(f"Root {idx}: ID = {r:.4f} mA, VGS = {vgs_cand:.4f} V (REJECTED: {reason})")

                if not valid_candidates:
                    is_cutoff = True
                    idq = 0.0
                    vgsq = vg
                else:
                    chosen = valid_candidates[0]
                    idq = max(0.0, float(chosen[0]))
                    vgsq = float(chosen[1])
                    equations.append(f"Selected Solution: {chosen[2]}")

    # DC Node Voltages & Headroom
    vs = float(idq * rs)
    vd = float(vdd - idq * rd)
    vdsq = float(vd - vs)
    upper_headroom = float(vdd - vd)

    if top == "feedback":
        vg = vd  # Exact equality for drain-to-gate feedback

    if dev in ("jfet", "dmosfet"):
        vp = float(params["vp"])
        vds_sat = float(max(0.0, vgsq - vp)) if not is_cutoff else 0.0
        lower_headroom = float(vdsq - (vgsq - vp))
    else:  # emosfet
        vt = float(params["vt"])
        vds_sat = float(max(0.0, vgsq - vt)) if not is_cutoff else 0.0
        lower_headroom = float(vdsq - (vgsq - vt))

    equations.extend([
        f"Source Node Voltage: VS = IDQ * RS = {idq:.4f} * {rs:.3f} = {vs:.4f} V",
        f"Drain Node Voltage: VD = VDD - IDQ * RD = {vdd:.3f} - ({idq:.4f} * {rd:.3f}) = {vd:.4f} V",
        f"Drain-to-Source Voltage: VDSQ = VD - VS = {vd:.4f} - {vs:.4f} = {vdsq:.4f} V",
        f"Saturation Pinch-Off Criterion: VDS,sat = {vds_sat:.4f} V",
        f"Upper Voltage Headroom: VDD - VD = {vdd:.3f} - {vd:.4f} = {upper_headroom:.4f} V",
        f"Lower Voltage Headroom: VDSQ - VDS,sat = {vdsq:.4f} - {vds_sat:.4f} = {lower_headroom:.4f} V",
    ])

    # Status Assessment
    if is_cutoff:
        status = "CUTOFF"
        valid_model = False
        message = (
            f"Device is in CUTOFF region (VGS = {vgsq:.3f} V <= threshold/pinch-off). "
            f"Channel is not conductive; drain current IDQ = 0 mA."
        )
    elif vdsq <= 0.0:
        status = "CRITICAL (UNPHYSICAL)"
        valid_model = False
        message = (
            f"Unphysical DC bias point (VDSQ = {vdsq:.3f} V <= 0 V). "
            f"Drain resistor drop exceeds supply voltage VDD; FET cannot sustain saturation current."
        )
    elif dev == "jfet" and vgsq > TOL:
        status = "WARNING (FORWARD-BIASED GATE)"
        valid_model = False
        message = (
            f"Gate-to-source PN junction is forward-biased (VGS = {vgsq:.3f} V > 0 V for N-channel JFET). "
            f"Gate conduction invalidates high input impedance reverse-bias model."
        )
    elif lower_headroom < -TOL:
        status = "WARNING (OHMIC REGION)"
        valid_model = False
        message = (
            f"Operating in Ohmic/Triode region (VDSQ = {vdsq:.3f} V < VDS,sat = {vds_sat:.3f} V, "
            f"lower headroom = {lower_headroom:.3f} V < 0 V). Channel behaves as a voltage-controlled resistor."
        )
    else:
        status = "SATURATION (SAFE)"
        valid_model = True
        message = (
            f"Optimal saturation mode (VDSQ = {vdsq:.3f} V >= VDS,sat = {vds_sat:.3f} V, "
            f"lower headroom = {lower_headroom:.3f} V >= 0 V). Channel is pinched off at drain; acts as a controlled current source."
        )

    equations.append(f"Operating Status Assessment: {status} -> {message}")

    # Generate visual curves
    curves = _generate_curves(dev, top, params, vgsq, idq, vg)

    return {
        "case_id": case_id,
        "device": dev,
        "bias": top,
        "status": status,
        "message": message,
        "valid_model": valid_model,
        "vgsq": float(vgsq),
        "idq": float(idq),
        "vg": float(vg),
        "vs": float(vs),
        "vd": float(vd),
        "vdsq": float(vdsq),
        "upper_headroom": float(upper_headroom),
        "lower_headroom": float(lower_headroom),
        "vds_sat": float(vds_sat),
        "equations": equations,
        "curves": curves,
    }
