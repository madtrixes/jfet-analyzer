# JFET Self-Bias & Voltage Headroom Analyzer (`jfet-headroom-calc`)

An interactive Python engineering tool designed for electrical engineering students and circuit designers to calculate, evaluate, and visualize the DC operating point (Q-point) and voltage headroom for N-channel JFET self-bias circuits.

---

## 1. Feature Summary

- **Strict Input Validation:** Enforces physical parameter rules ($I_{DSS} > 0$, $V_P < 0$, $V_{DD} > 0$, $R_D > 0$, $R_S \ge 0$) with informative error messages and immediate execution halt on invalid inputs (e.g., Test Case J6).
- **Shockley Transfer Characteristic:** Generates the smooth theoretical transfer curve $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$ across the active range $[V_P, 0]$.
- **Robust Q-Point Solver:**
  - Handles **Zero-Bias ($R_S = 0$)** without division-by-zero errors ($V_{GSQ} = 0\text{ V}, I_{DQ} = I_{DSS}$).
  - Solves the quadratic self-bias equation ($R_S > 0$) and reliably filters the **physical root** in the range $V_P \le V_{GS} \le 0$.
- **Voltage Headroom Analysis:** Computes DC node voltages ($V_S, V_D, V_{DS}$) along with:
  - **Upper Headroom:** $V_{DD} - V_{DQ}$ (margin to positive supply rail).
  - **Lower Headroom:** $V_{DSQ} - (V_{GSQ} - V_P)$ (margin to ohmic/triode boundary).
- **3-Tier Status Assessment:**
  - `SATURATION (SAFE)`: $\text{Lower Headroom} \ge 0\text{ V}$.
  - `WARNING (OHMIC REGION)`: $V_{DSQ} > 0\text{ V}$ and $\text{Lower Headroom} < 0\text{ V}$.
  - `CRITICAL (UNPHYSICAL)`: $V_{DSQ} \le 0\text{ V}$.
- **Comprehensive Visualization & PNG Export:** Overlays Shockley curve, load line, Q-point marker, and warning boxes. Automatically exports `jfet_bias_plot.png` at 150 DPI before opening the GUI plot.

---

## 2. Project Folder Structure

```text
jfet-analyzer/
├── .gitignore                # Git exclusions (plots, caches, bytecode)
├── requirements.txt          # Python dependencies (numpy, matplotlib)
├── main.py                   # Interactive CLI entry point
├── src/
│   ├── __init__.py           # Package exports
│   └── jfet_calc.py          # Core math, solver, validation, and plotting
├── tests/
│   └── test_jfet.py          # Automated pytest suite (11 unit tests)
├── docs/
│   ├── ideas.md              # Project scope and initial AI review
│   ├── design.md             # Functional requirements and Mermaid flowchart
│   ├── plan.md               # Implementation roadmap and milestones
│   ├── validation.md         # Automated test results & J1–J6 validation matrix
│   └── reflection.md         # Development workflow reflection & learnings
└── README.md                 # Project documentation
```

---

## 3. Installation

Ensure Python 3.8+ is installed on your system.

Install dependencies from the repository root:
```powershell
py -m pip install -r requirements.txt
```

---

## 4. Usage

Run the interactive CLI application:
```powershell
py main.py
```

### Running Automated Tests
```powershell
py -m pytest -v
```

---

## 5. Sample CLI Output

### Standard Self-Bias Configuration (Test Case J1)

```text
============================================================
   N-Channel JFET Self-Bias & Headroom Analyzer
============================================================
Please enter the circuit and device parameters:
  IDSS (mA)                         : 10
  VP (V, negative for N-channel)    : -4
  VDD (V)                           : 15
  RD (kΩ)                           : 1.0
  RS (kΩ)                           : 0.5

[INFO] Inputs validated successfully.

============================================================
                 DC BIAS & HEADROOM SUMMARY
============================================================
  Operating Q-Point:
    VGSQ           :     -1.681 V
    IDQ            :      3.362 mA

  DC Node Voltages:
    VSQ            :      1.681 V
    VDQ            :     11.638 V
    VDSQ           :      9.958 V

  Voltage Headrooms:
    Upper Headroom :      3.362 V  (VDD - VDQ)
    Lower Headroom :      7.638 V  (VDSQ - (VGSQ - VP))

  Operating Status : SATURATION (SAFE)
============================================================

[INFO] Saving plot to 'jfet_bias_plot.png' (dpi=150) and rendering...
[INFO] Plot complete.
```

### Invalid Input Rejection (Test Case J6)

```text
============================================================
   N-Channel JFET Self-Bias & Headroom Analyzer
============================================================
Please enter the circuit and device parameters:
  IDSS (mA)                         : 10
  VP (V, negative for N-channel)    : 4
  VDD (V)                           : 15
  RD (kΩ)                           : 1.0
  RS (kΩ)                           : 0.5

[ERROR] Input validation failed: VP must be strictly negative for N-channel JFET (VP < 0), got: 4.0 V
Execution halted. No plot generated.
```
