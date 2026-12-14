"""Automated test suite for JFET DC Bias & Headroom Analyzer (Milestones 1 & 2)."""

import pytest
import numpy as np
from src.jfet_calc import (
    validate_inputs,
    calculate_transfer_curve,
    solve_q_point,
    calculate_dc_bias_and_headroom,
    assess_status,
)


def test_input_validation_valid():
    """Verify that standard valid inputs do not raise errors."""
    validate_inputs(idss=10.0, vp=-4.0, vdd=15.0, rd=1.0, rs=0.5)
    validate_inputs(idss=5.0, vp=-2.0, vdd=12.0, rd=2.0, rs=0.0)  # RS == 0 is valid


def test_input_validation_invalid_idss():
    with pytest.raises(ValueError, match="IDSS"):
        validate_inputs(idss=0.0, vp=-4.0, vdd=15.0, rd=1.0, rs=0.5)
    with pytest.raises(ValueError, match="IDSS"):
        validate_inputs(idss=-2.0, vp=-4.0, vdd=15.0, rd=1.0, rs=0.5)


def test_input_validation_invalid_vp():
    with pytest.raises(ValueError, match="VP"):
        validate_inputs(idss=10.0, vp=0.0, vdd=15.0, rd=1.0, rs=0.5)
    with pytest.raises(ValueError, match="VP"):
        validate_inputs(idss=10.0, vp=2.0, vdd=15.0, rd=1.0, rs=0.5)


def test_input_validation_invalid_vdd():
    with pytest.raises(ValueError, match="VDD"):
        validate_inputs(idss=10.0, vp=-4.0, vdd=0.0, rd=1.0, rs=0.5)
    with pytest.raises(ValueError, match="VDD"):
        validate_inputs(idss=10.0, vp=-4.0, vdd=-15.0, rd=1.0, rs=0.5)


def test_input_validation_invalid_rd():
    with pytest.raises(ValueError, match="RD"):
        validate_inputs(idss=10.0, vp=-4.0, vdd=15.0, rd=0.0, rs=0.5)
    with pytest.raises(ValueError, match="RD"):
        validate_inputs(idss=10.0, vp=-4.0, vdd=15.0, rd=-1.0, rs=0.5)


def test_input_validation_invalid_rs():
    with pytest.raises(ValueError, match="RS"):
        validate_inputs(idss=10.0, vp=-4.0, vdd=15.0, rd=1.0, rs=-0.1)


def test_calculate_transfer_curve():
    idss, vp = 8.0, -3.0
    vgs, ids = calculate_transfer_curve(idss, vp, num_points=100)
    assert len(vgs) == 100
    assert len(ids) == 100
    assert np.isclose(vgs[0], vp)
    assert np.isclose(ids[0], 0.0)
    assert np.isclose(vgs[-1], 0.0)
    assert np.isclose(ids[-1], idss)


def test_solve_q_point_zero_bias():
    """AC-01 / J4: RS = 0 gives VGSQ = 0 and IDQ = IDSS without ZeroDivisionError."""
    idss, vp, rs = 10.0, -4.0, 0.0
    vgsq, idq = solve_q_point(idss, vp, rs)
    assert vgsq == 0.0
    assert idq == idss


def test_solve_q_point_self_bias():
    """AC-01 / J1-J3: Quadratic solver picks physical root in [VP, 0] and [0, IDSS]."""
    idss, vp, rs = 10.0, -4.0, 0.5
    vgsq, idq = solve_q_point(idss, vp, rs)

    # Check physical bounds
    assert vp <= vgsq <= 0.0
    assert 0.0 <= idq <= idss

    # Check self-bias equation: VGS = -ID * RS
    assert np.isclose(vgsq, -idq * rs)

    # Check Shockley equation: ID = IDSS * (1 - VGS / VP)^2
    expected_id = idss * (1.0 - (vgsq / vp)) ** 2
    assert np.isclose(idq, expected_id, atol=1e-5)


def test_calculate_dc_bias_and_headroom():
    idss, vp, vdd, rd, rs = 10.0, -4.0, 15.0, 1.0, 0.5
    vgsq, idq = solve_q_point(idss, vp, rs)
    bias = calculate_dc_bias_and_headroom(idss, vp, vdd, rd, rs, vgsq, idq)

    assert np.isclose(bias["vsq"], idq * rs)
    assert np.isclose(bias["vdq"], vdd - (idq * rd))
    assert np.isclose(bias["vdsq"], bias["vdq"] - bias["vsq"])
    assert np.isclose(bias["upper_headroom"], vdd - bias["vdq"])
    assert np.isclose(bias["lower_headroom"], bias["vdsq"] - (vgsq - vp))


def test_3tier_status_assessment():
    # Tier 1: SATURATION (SAFE) when lower_headroom >= 0
    assert assess_status(vdsq=5.0, lower_headroom=2.0) == "SATURATION (SAFE)"
    assert assess_status(vdsq=5.0, lower_headroom=0.0) == "SATURATION (SAFE)"

    # Tier 2: WARNING (OHMIC REGION) when vdsq > 0 and lower_headroom < 0
    assert assess_status(vdsq=1.5, lower_headroom=-0.8) == "WARNING (OHMIC REGION)"

    # Tier 3: CRITICAL (UNPHYSICAL) when vdsq <= 0
    assert assess_status(vdsq=0.0, lower_headroom=-2.0) == "CRITICAL (UNPHYSICAL)"
    assert assess_status(vdsq=-1.2, lower_headroom=-5.0) == "CRITICAL (UNPHYSICAL)"
