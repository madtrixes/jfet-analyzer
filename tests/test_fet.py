"""Automated test suite for Lab 06 FET DC Bias & Q-Point Analyzer (EE01–EE09)."""

from __future__ import annotations
import json
import math
import pytest
from src.fet_calc import (
    analyze_fet,
    validate_fet_inputs,
    SUPPORTED_TOPOLOGIES,
    REFERENCE_PRESETS,
)


# ---------------------------------------------------------------------------
# 1. Topology & Presets Verification
# ---------------------------------------------------------------------------

def test_supported_topologies_structure():
    assert "jfet" in SUPPORTED_TOPOLOGIES
    assert "dmosfet" in SUPPORTED_TOPOLOGIES
    assert "emosfet" in SUPPORTED_TOPOLOGIES

    assert set(SUPPORTED_TOPOLOGIES["jfet"]) == {"fixed", "self", "divider"}
    assert set(SUPPORTED_TOPOLOGIES["dmosfet"]) == {"fixed", "self", "divider"}
    assert set(SUPPORTED_TOPOLOGIES["emosfet"]) == {"fixed", "divider", "feedback"}

    # Exactly 9 combinations
    total = sum(len(biases) for biases in SUPPORTED_TOPOLOGIES.values())
    assert total == 9


def test_reference_presets_keys():
    expected_keys = [f"EE0{i}" for i in range(1, 10)]
    for key in expected_keys:
        assert key in REFERENCE_PRESETS
        preset = REFERENCE_PRESETS[key]
        assert "device" in preset
        assert "bias" in preset
        assert "params" in preset
        assert preset["bias"] in SUPPORTED_TOPOLOGIES[preset["device"]]


# ---------------------------------------------------------------------------
# 2. EE01–EE09 Reference Calculations
# ---------------------------------------------------------------------------

def test_ee01_jfet_fixed():
    """EE01: JFET Fixed Bias (VDD=15, RD=1, RS=0, IDSS=8, VP=-4, VG=-1)."""
    p = REFERENCE_PRESETS["EE01"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    assert math.isclose(res["vgsq"], -1.0, abs_tol=1e-5)
    # ID = 8 * (1 - (-1)/(-4))^2 = 8 * (0.75)^2 = 4.5 mA
    assert math.isclose(res["idq"], 4.5, abs_tol=1e-5)
    assert math.isclose(res["vs"], 0.0, abs_tol=1e-5)
    assert math.isclose(res["vd"], 10.5, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 10.5, abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], 3.0, abs_tol=1e-5)
    assert math.isclose(res["upper_headroom"], 4.5, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 7.5, abs_tol=1e-5)


def test_ee02_jfet_self():
    """EE02: JFET Self Bias (VDD=15, RD=2, RS=1, IDSS=8, VP=-4)."""
    p = REFERENCE_PRESETS["EE02"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    # Roots of 0.5 ID^2 - 5 ID + 8 = 0 are ID=2 and ID=8.
    # ID=2 gives VGS = -2 >= -4 (Valid). ID=8 gives VGS = -8 < -4 (Rejected).
    assert math.isclose(res["idq"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["vgsq"], -2.0, abs_tol=1e-5)
    assert math.isclose(res["vs"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["vd"], 11.0, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 9.0, abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["upper_headroom"], 4.0, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 7.0, abs_tol=1e-5)


def test_ee03_jfet_divider():
    """EE03: JFET Divider Bias (VDD=15, RD=1, RS=1, IDSS=8, VP=-4, R1=400, R2=100)."""
    p = REFERENCE_PRESETS["EE03"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    # VG = 15 * 100 / 500 = 3.0 V
    assert math.isclose(res["vg"], 3.0, abs_tol=1e-5)
    # Quadratic root gives ID = 8 - sqrt(15) ≈ 4.1270 mA
    expected_id = 8.0 - math.sqrt(15.0)
    expected_vgs = 3.0 - expected_id
    assert math.isclose(res["idq"], expected_id, abs_tol=1e-5)
    assert math.isclose(res["vgsq"], expected_vgs, abs_tol=1e-5)
    assert math.isclose(res["vs"], expected_id * 1.0, abs_tol=1e-5)
    assert math.isclose(res["vd"], 15.0 - expected_id * 1.0, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 15.0 - 2.0 * expected_id, abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], expected_vgs - (-4.0), abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], math.sqrt(15.0), abs_tol=1e-5)


def test_ee04_dmosfet_fixed():
    """EE04: d-MOSFET Fixed Bias (VDD=15, RD=0.5, RS=0, IDSS=8, VP=-4, VG=1)."""
    p = REFERENCE_PRESETS["EE04"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    # Enhancement mode VGS = 1.0 V > 0 is allowed for d-MOSFET
    assert math.isclose(res["vgsq"], 1.0, abs_tol=1e-5)
    # ID = 8 * (1 - 1/(-4))^2 = 8 * (1.25)^2 = 12.5 mA
    assert math.isclose(res["idq"], 12.5, abs_tol=1e-5)
    assert math.isclose(res["vs"], 0.0, abs_tol=1e-5)
    assert math.isclose(res["vd"], 8.75, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 8.75, abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], 5.0, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 3.75, abs_tol=1e-5)


def test_ee05_dmosfet_self():
    """EE05: d-MOSFET Self Bias (VDD=15, RD=2, RS=1, IDSS=8, VP=-4)."""
    p = REFERENCE_PRESETS["EE05"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    assert math.isclose(res["idq"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["vgsq"], -2.0, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 9.0, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 7.0, abs_tol=1e-5)


def test_ee06_dmosfet_divider():
    """EE06: d-MOSFET Divider Bias (VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=-4, R1=400, R2=100)."""
    p = REFERENCE_PRESETS["EE06"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    assert math.isclose(res["vg"], 3.0, abs_tol=1e-5)
    # Analytical root: ID = 60 - 25 * sqrt(3.8) ≈ 11.266028 mA
    expected_id = 60.0 - 25.0 * math.sqrt(3.8)
    expected_vgs = 3.0 - 0.2 * expected_id
    assert math.isclose(res["idq"], expected_id, abs_tol=1e-5)
    assert math.isclose(res["vgsq"], expected_vgs, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 15.0 - 0.7 * expected_id, abs_tol=1e-5)
    assert res["lower_headroom"] > 0.0


def test_ee07_emosfet_fixed():
    """EE07: e-MOSFET Fixed Bias (VDD=15, RD=2, RS=0, VT=2, K=1, VG=4)."""
    p = REFERENCE_PRESETS["EE07"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    assert math.isclose(res["vgsq"], 4.0, abs_tol=1e-5)
    # ID = 1 * (4 - 2)^2 = 4.0 mA
    assert math.isclose(res["idq"], 4.0, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 7.0, abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 5.0, abs_tol=1e-5)


def test_ee08_emosfet_divider():
    """EE08: e-MOSFET Divider Bias (VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100)."""
    p = REFERENCE_PRESETS["EE08"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    # VG = 15 * 100 / 300 = 5.0 V
    assert math.isclose(res["vg"], 5.0, abs_tol=1e-5)
    # Quadratic gives ID = 2.0 mA, VGS = 5.0 - 2.0 * 0.5 = 4.0 V
    assert math.isclose(res["idq"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["vgsq"], 4.0, abs_tol=1e-5)
    assert math.isclose(res["vs"], 1.0, abs_tol=1e-5)
    assert math.isclose(res["vd"], 11.0, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 10.0, abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 8.0, abs_tol=1e-5)


def test_ee09_emosfet_feedback():
    """EE09: e-MOSFET Feedback Bias (VDD=12, RD=2, RS=0, VT=2, K=1)."""
    p = REFERENCE_PRESETS["EE09"]
    res = analyze_fet(p["device"], p["bias"], p["params"])

    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    # Quadratic gives ID = 4.0 mA, VGS = 4.0 V
    assert math.isclose(res["idq"], 4.0, abs_tol=1e-5)
    assert math.isclose(res["vgsq"], 4.0, abs_tol=1e-5)
    assert math.isclose(res["vdsq"], 4.0, abs_tol=1e-5)
    # Essential drain-to-gate feedback condition: VG == VD
    assert math.isclose(res["vg"], res["vd"], abs_tol=1e-5)
    assert math.isclose(res["vds_sat"], 2.0, abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], 2.0, abs_tol=1e-5)


# ---------------------------------------------------------------------------
# 3. Model Consistency Checks Across All Presets
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("preset_key", [f"EE0{i}" for i in range(1, 10)])
def test_all_presets_physical_consistency(preset_key: str):
    preset = REFERENCE_PRESETS[preset_key]
    res = analyze_fet(preset["device"], preset["bias"], preset["params"])

    # 1. Device current model consistency: ID(VGSQ) ≈ IDQ
    if preset["device"] in ("jfet", "dmosfet"):
        idss = preset["params"]["idss"]
        vp = preset["params"]["vp"]
        expected_id = idss * ((1.0 - (res["vgsq"] / vp)) ** 2)
    else:  # emosfet
        k = preset["params"]["k"]
        vt = preset["params"]["vt"]
        expected_id = k * ((res["vgsq"] - vt) ** 2)
    assert math.isclose(res["idq"], expected_id, abs_tol=1e-4)

    # 2. DC load line voltage consistency: VDSQ ≈ VDD - IDQ*(RD+RS)
    vdd = preset["params"]["vdd"]
    rd = preset["params"]["rd"]
    rs = preset["params"].get("rs", 0.0)
    expected_vdsq = vdd - res["idq"] * (rd + rs)
    assert math.isclose(res["vdsq"], expected_vdsq, abs_tol=1e-4)

    # 3. Node voltage consistency
    assert math.isclose(res["vdsq"], res["vd"] - res["vs"], abs_tol=1e-5)
    assert math.isclose(res["upper_headroom"], vdd - res["vd"], abs_tol=1e-5)
    assert math.isclose(res["lower_headroom"], res["vdsq"] - res["vds_sat"], abs_tol=1e-5)


# ---------------------------------------------------------------------------
# 4. JSON Serializability & Curves Integrity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("preset_key", [f"EE0{i}" for i in range(1, 10)])
def test_json_serializability_and_curves(preset_key: str):
    preset = REFERENCE_PRESETS[preset_key]
    res = analyze_fet(preset["device"], preset["bias"], preset["params"])

    # Must serialize with standard json.dumps without error (no numpy types)
    serialized = json.dumps(res)
    assert isinstance(serialized, str)

    # Check curves dictionary structure
    curves = res["curves"]
    assert "transfer" in curves
    assert "bias" in curves
    assert "load_line" in curves

    # Check list types
    for curve_name in ("transfer", "bias", "load_line"):
        for coord in curves[curve_name].values():
            assert isinstance(coord, list)
            assert len(coord) > 0
            assert all(isinstance(val, (int, float)) for val in coord)

    # Load line endpoints verification: (0, VDD/(RD+RS)) to (VDD, 0)
    vdd = preset["params"]["vdd"]
    rd = preset["params"]["rd"]
    rs = preset["params"].get("rs", 0.0)
    load = curves["load_line"]
    assert math.isclose(load["vds"][0], 0.0, abs_tol=1e-5)
    assert math.isclose(load["id"][0], vdd / (rd + rs), abs_tol=1e-5)
    assert math.isclose(load["vds"][-1], vdd, abs_tol=1e-5)
    assert math.isclose(load["id"][-1], 0.0, abs_tol=1e-5)


# ---------------------------------------------------------------------------
# 5. Step-by-Step Equations Detailed Verification
# ---------------------------------------------------------------------------

def test_equation_steps_include_quadratic_details():
    """Verify quadratic A, B, C, roots, and rejection explanations appear in equations."""
    res = analyze_fet("jfet", "self", {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})
    eq_text = "\n".join(res["equations"])

    assert "Quadratic Form" in eq_text
    assert "A =" in eq_text
    assert "B =" in eq_text
    assert "C =" in eq_text
    assert "Discriminant" in eq_text
    assert "REJECTED" in eq_text
    assert "PHYSICALLY VALID" in eq_text


# ---------------------------------------------------------------------------
# 6. Edge Cases & Status Classifications
# ---------------------------------------------------------------------------

def test_edge_case_rs_zero_direct_solving():
    """RS == 0 in fixed bias evaluates directly without division by zero."""
    res = analyze_fet("jfet", "fixed", {"vdd": 15.0, "rd": 1.0, "rs": 0.0, "idss": 8.0, "vp": -4.0, "vg": -2.0})
    assert res["status"] == "SATURATION (SAFE)"
    assert res["valid_model"] is True
    assert math.isclose(res["vgsq"], -2.0)
    assert math.isclose(res["idq"], 2.0)


def test_jfet_forward_biased_gate():
    """JFET with VG > 0 gives WARNING (FORWARD-BIASED GATE) while returning computed values."""
    res = analyze_fet("jfet", "fixed", {"vdd": 15.0, "rd": 1.0, "rs": 0.0, "idss": 8.0, "vp": -4.0, "vg": 1.0})
    assert res["status"] == "WARNING (FORWARD-BIASED GATE)"
    assert res["valid_model"] is False
    assert math.isclose(res["vgsq"], 1.0)
    assert math.isclose(res["idq"], 12.5)
    # Curves and voltages must still be returned for pedagogical UI plotting
    assert len(res["curves"]["transfer"]["vgs"]) > 0
    assert "forward-biased" in res["message"].lower()


def test_low_vdd_ohmic_region():
    """Low VDD causes VDS < VDS,sat (lower_headroom < 0) -> WARNING (OHMIC REGION)."""
    # EE02 with very low VDD = 4.0 V:
    # IDQ = 2.0 mA, VS = 2.0 V, VD = 4 - 2*2 = 0 V => Wait, VD=0 is VDS= -2 (Critical).
    # Let's pick VDD = 7.0 V:
    # IDQ = 2.0 mA, VS = 2.0 V, VD = 7.0 - 4.0 = 3.0 V => VDS = 1.0 V.
    # VDS,sat = -2 - (-4) = 2.0 V. Lower headroom = 1.0 - 2.0 = -1.0 V < 0.
    res = analyze_fet("jfet", "self", {"vdd": 7.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})
    assert res["status"] == "WARNING (OHMIC REGION)"
    assert res["valid_model"] is False
    assert res["vdsq"] > 0.0
    assert res["lower_headroom"] < 0.0


def test_very_low_vdd_critical_unphysical():
    """Excessive drain resistor drop causes VDS <= 0 -> CRITICAL (UNPHYSICAL)."""
    # VDD = 2.0 V, ID = 2.0 mA, RD = 2.0 kΩ, RS = 1.0 kΩ => VD = -2 V, VS = 2 V => VDS = -4 V
    res = analyze_fet("jfet", "self", {"vdd": 2.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})
    assert res["status"] == "CRITICAL (UNPHYSICAL)"
    assert res["valid_model"] is False
    assert res["vdsq"] <= 0.0


def test_emosfet_cutoff():
    """e-MOSFET with VG <= VT enters CUTOFF with ID = 0."""
    res = analyze_fet("emosfet", "fixed", {"vdd": 15.0, "rd": 2.0, "rs": 0.0, "vt": 2.0, "k": 1.0, "vg": 1.5})
    assert res["status"] == "CUTOFF"
    assert res["valid_model"] is False
    assert math.isclose(res["idq"], 0.0)
    assert math.isclose(res["vs"], 0.0)
    assert math.isclose(res["vd"], 15.0)
    assert math.isclose(res["vdsq"], 15.0)
    assert math.isclose(res["vds_sat"], 0.0)


def test_jfet_cutoff():
    """JFET with VG <= VP enters CUTOFF with ID = 0."""
    res = analyze_fet("jfet", "fixed", {"vdd": 15.0, "rd": 1.0, "rs": 0.0, "idss": 8.0, "vp": -4.0, "vg": -5.0})
    assert res["status"] == "CUTOFF"
    assert res["valid_model"] is False
    assert math.isclose(res["idq"], 0.0)
    assert math.isclose(res["vdsq"], 15.0)


def test_unsupported_topologies_and_devices():
    """Invalid devices or topologies return INVALID_INPUT without crashing."""
    # Unsupported: e-MOSFET does not support self-bias (since self-bias produces VGS <= 0)
    res1 = analyze_fet("emosfet", "self", {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "vt": 2.0, "k": 1.0})
    assert res1["status"] == "INVALID_INPUT"
    assert res1["valid_model"] is False

    # Unsupported: JFET does not use drain-feedback bias in standard catalog
    res2 = analyze_fet("jfet", "feedback", {"vdd": 15.0, "rd": 2.0, "rs": 0.0, "idss": 8.0, "vp": -4.0})
    assert res2["status"] == "INVALID_INPUT"
    assert res2["valid_model"] is False

    # Unknown device
    res3 = analyze_fet("bjt", "fixed", {"vdd": 15.0, "rd": 1.0})
    assert res3["status"] == "INVALID_INPUT"
    assert res3["valid_model"] is False


def test_invalid_parameters():
    """Violations of physical parameter bounds return INVALID_INPUT."""
    # VDD <= 0
    res = analyze_fet("jfet", "self", {"vdd": -15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})
    assert res["status"] == "INVALID_INPUT"

    # RD <= 0
    res = analyze_fet("jfet", "self", {"vdd": 15.0, "rd": 0.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})
    assert res["status"] == "INVALID_INPUT"

    # RS < 0
    res = analyze_fet("jfet", "self", {"vdd": 15.0, "rd": 2.0, "rs": -0.5, "idss": 8.0, "vp": -4.0})
    assert res["status"] == "INVALID_INPUT"

    # IDSS <= 0
    res = analyze_fet("jfet", "self", {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 0.0, "vp": -4.0})
    assert res["status"] == "INVALID_INPUT"

    # VP >= 0 (N-channel requires VP < 0)
    res = analyze_fet("jfet", "self", {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": 2.0})
    assert res["status"] == "INVALID_INPUT"

    # Missing divider resistors R1 or R2
    res = analyze_fet("jfet", "divider", {"vdd": 15.0, "rd": 1.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})
    assert res["status"] == "INVALID_INPUT"

    # Divider R1 <= 0
    res = analyze_fet("jfet", "divider", {"vdd": 15.0, "rd": 1.0, "rs": 1.0, "idss": 8.0, "vp": -4.0, "r1": -10.0, "r2": 100.0})
    assert res["status"] == "INVALID_INPUT"

    # e-MOSFET VT <= 0 or K <= 0
    res = analyze_fet("emosfet", "fixed", {"vdd": 15.0, "rd": 2.0, "rs": 0.0, "vt": -2.0, "k": 1.0, "vg": 4.0})
    assert res["status"] == "INVALID_INPUT"

    res = analyze_fet("emosfet", "fixed", {"vdd": 15.0, "rd": 2.0, "rs": 0.0, "vt": 2.0, "k": -1.0, "vg": 4.0})
    assert res["status"] == "INVALID_INPUT"


def test_validate_fet_inputs_raises():
    """validate_fet_inputs directly raises ValueError for invalid params."""
    with pytest.raises(ValueError, match="VDD"):
        validate_fet_inputs("jfet", "self", {"vdd": 0.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0})

    with pytest.raises(ValueError, match="Unsupported FET device"):
        validate_fet_inputs("unknown", "self", {"vdd": 15.0, "rd": 2.0})


# ---------------------------------------------------------------------------
# 7. Circuit Sensitivity Checks
# ---------------------------------------------------------------------------

def test_circuit_sensitivities():
    """Verify physical sensitivities:
    - Increasing RS decreases IDQ (source degeneration / stabilization).
    - Increasing VDD in self-bias increases VDSQ while IDQ remains constant.
    - Increasing RD decreases VDSQ and lower headroom.
    """
    base_params = {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0}
    res_base = analyze_fet("jfet", "self", base_params)

    # 1. Increase RS from 1.0 to 2.0 kΩ
    res_rs2 = analyze_fet("jfet", "self", {**base_params, "rs": 2.0})
    assert res_rs2["idq"] < res_base["idq"]

    # 2. Increase VDD from 15 to 20 V
    res_vdd20 = analyze_fet("jfet", "self", {**base_params, "vdd": 20.0})
    assert math.isclose(res_vdd20["idq"], res_base["idq"], abs_tol=1e-5)
    assert res_vdd20["vdsq"] > res_base["vdsq"]

    # 3. Increase RD from 2.0 to 3.0 kΩ
    res_rd3 = analyze_fet("jfet", "self", {**base_params, "rd": 3.0})
    assert math.isclose(res_rd3["idq"], res_base["idq"], abs_tol=1e-5)
    assert res_rd3["vdsq"] < res_base["vdsq"]
    assert res_rd3["lower_headroom"] < res_base["lower_headroom"]
