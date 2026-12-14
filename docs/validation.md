# Test & Validation Report: `jfet-headroom-calc`

## 1. Automated Test Suite Results (`pytest`)

The test suite in `tests/test_jfet.py` tests input validation, transfer curve generation, Q-point solver edge cases, DC bias/headroom formulas, and the 3-tier status evaluation logic.

```text
============================= test session starts =============================
platform win32 -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: D:\ENG29 2121 -COMPUTER PROGRAMMING FOR ELECTRICAL ENGINEERS\Lab 005\jfet-analyzer
plugins: playwright-0.10.0
collected 11 items

tests/test_jfet.py::test_input_validation_valid PASSED                   [  9%]
tests/test_jfet.py::test_input_validation_invalid_idss PASSED            [ 18%]
tests/test_jfet.py::test_input_validation_invalid_vp PASSED              [ 27%]
tests/test_jfet.py::test_input_validation_invalid_vdd PASSED             [ 36%]
tests/test_jfet.py::test_input_validation_invalid_rd PASSED              [ 45%]
tests/test_jfet.py::test_input_validation_invalid_rs PASSED              [ 54%]
tests/test_jfet.py::test_calculate_transfer_curve PASSED                 [ 63%]
tests/test_jfet.py::test_solve_q_point_zero_bias PASSED                  [ 72%]
tests/test_jfet.py::test_solve_q_point_self_bias PASSED                  [ 81%]
tests/test_jfet.py::test_calculate_dc_bias_and_headroom PASSED           [ 90%]
tests/test_jfet.py::test_3tier_status_assessment PASSED                  [100%]

============================= 11 passed in 0.93s ==============================
```

All 11 unit tests passed with 100% pass rate.

---

## 2. Test Cases J1–J6 Validation Matrix

The following table summarizes all verified lab test cases, confirming numerical agreement with theoretical calculations and acceptance criteria.

| Case ID | $I_{DSS}$ (mA) | $V_P$ (V) | $V_{DD}$ (V) | $R_D$ (k$\Omega$) | $R_S$ (k$\Omega$) | $V_{GSQ}$ (V) | $I_{DQ}$ (mA) | $V_{DSQ}$ (V) | Upper Headroom (V) | Lower Headroom (V) | Operating Status | Expected Behavior / Acceptance Check |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **J1** | 10.0 | -4.0 | 15.0 | 1.0 | 0.5 | **-1.681** | **3.362** | **9.958** | **3.362** | **+7.638** | `SATURATION (SAFE)` | Normal self-bias. Large positive lower headroom; safe saturation operation. |
| **J2** | 8.0 | -2.0 | 20.0 | 1.5 | 1.0 | **-1.219** | **1.219** | **16.952** | **1.829** | **+16.171** | `SATURATION (SAFE)` | High $V_{DD}$ and moderate $R_S$. Generous lower headroom; safe saturation operation. |
| **J3** | 12.0 | -5.0 | 18.0 | 0.8 | 0.2 | **-1.308** | **6.542** | **11.458** | **5.233** | **+7.767** | `SATURATION (SAFE)` | Low $R_S$ bias. Higher quiescent current $I_{DQ}$; safe saturation operation. |
| **J4** | 10.0 | -4.0 | 15.0 | 0.8 | 0.0 | **0.000** | **10.000** | **7.000** | **8.000** | **+3.000** | `SATURATION (SAFE)` | **Zero-bias boundary ($R_S=0$).** No `ZeroDivisionError`; $V_{GSQ}=0\text{ V}, I_{DQ}=I_{DSS}$. |
| **J5a** | 10.0 | -4.0 | 8.0 | 1.5 | 0.5 | **-1.681** | **3.362** | **1.277** | **5.042** | **-1.042** | `WARNING (OHMIC REGION)` | Low $V_{DD}$ / high $R_D$. $V_{DSQ} > 0\text{ V}$ but $V_{DSQ} < V_{GSQ}-V_P$. Device entered Ohmic region; warning displayed on plot. |
| **J5b** | 10.0 | -4.0 | 5.0 | 1.5 | 0.5 | **-1.681** | **3.362** | **-1.723** | **5.042** | **-4.042** | `CRITICAL (UNPHYSICAL)` | Insufficient supply voltage. $V_{DSQ} \le 0\text{ V}$. Operating point violates basic circuit physics. Critical warning flagged. |
| **J6** | 10.0 | +4.0 | 15.0 | 1.0 | 0.5 | — | — | — | — | — | **Validation Error** | **Rejected immediately.** Raises `ValueError: VP must be strictly negative for N-channel JFET (VP < 0)`. Halts without generating plot. |

---

## 3. Physical Root Selection & Shockley Model Validity

### 3.1 Mathematical Derivation & Physical Root Selection

For self-bias ($R_S > 0$), the gate-to-source bias is constrained by Ohm's Law across the source resistor:
$$V_{GS} = -I_D R_S$$

Substituting this relationship into Shockley's equation for an N-channel JFET in saturation yields:
$$I_D = I_{DSS} \left(1 - \frac{V_{GS}}{V_P}\right)^2 = I_{DSS} \left(1 + \frac{I_D R_S}{V_P}\right)^2$$

Expanding and rearranging into standard quadratic form $A \cdot I_D^2 + B \cdot I_D + C = 0$:
$$A = \frac{I_{DSS} R_S^2}{V_P^2}, \quad B = \frac{2 I_{DSS} R_S}{V_P} - 1, \quad C = I_{DSS}$$

The quadratic formula yields two mathematical roots:
$$I_{D1, D2} = \frac{-B \pm \sqrt{B^2 - 4AC}}{2A}$$

Because the parabola of Shockley's quadratic formula opens upward and doubles back for $V_{GS} < V_P$, one root corresponds to the physical operating point on the active branch ($V_P \le V_{GS} \le 0$, $0 \le I_D \le I_{DSS}$), while the second root falls outside the physical boundary (where $V_{GS} < V_P$, which would physically correspond to a reverse-pinched off state where Shockley's square-law no longer holds).

The solver in `src/jfet_calc.py` strictly filters candidate roots using numerical tolerances:
$$V_P - 10^{-9} \le V_{GSQ} \le 10^{-9} \quad \text{and} \quad -10^{-9} \le I_{DQ} \le I_{DSS} + 10^{-9}$$
This guarantees that only the authentic physical Q-point is returned and plotted.

### 3.2 Shockley Model-Validity & Voltage Headroom Constraints

Shockley's equation assumes the JFET operates in the **Saturation (Pinch-off / Active) Region**, where drain current is independent of $V_{DS}$. This condition holds if and only if:
$$V_{DS} \ge V_{GS} - V_P$$

To provide clear engineering insight, the program computes two voltage margins:
1. **Upper Headroom:** $\text{Headroom}_{\text{upper}} = V_{DD} - V_D = I_{DQ} R_D$. Represents the maximum positive voltage swing before clipping at $V_{DD}$.
2. **Lower Headroom:** $\text{Headroom}_{\text{lower}} = V_{DSQ} - (V_{GSQ} - V_P)$. Represents the margin remaining before the channel enters the Ohmic (triode) region.

### 3.3 3-Tier Status Logic

Rather than assuming all mathematical solutions are physically operational in saturation, the analyzer implements a 3-tier classification:
- **`SATURATION (SAFE)`:** $\text{Lower Headroom} \ge 0\text{ V}$. The transistor operates securely within the saturation region.
- **`WARNING (OHMIC REGION)`:** $\text{Lower Headroom} < 0\text{ V}$ and $V_{DSQ} > 0\text{ V}$. The transistor has entered the triode/ohmic region; the Shockley saturation current formula overestimates current, and amplifier gain will collapse.
- **`CRITICAL (UNPHYSICAL)`:** $V_{DSQ} \le 0\text{ V}$. Supply voltage is insufficient to sustain the calculated bias; the drain voltage drops below source voltage.
