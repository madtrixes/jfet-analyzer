# Field-Effect Transistor (FET) Bias & Q-Point Analyzer

A comprehensive, multimodal Python engineering suite designed for electrical engineering students and circuit designers to calculate, evaluate, and visualize the DC operating point (Q-point) and voltage headroom for field-effect transistors.

The repository supports two integrated interfaces:
- **Lab 06 (Web Application — `feat/lab6-fet-web-app`):** Full-stack Flask web application supporting **3 FET device families** across **9 DC bias topologies** (EE01–EE09) with interactive SVG curve visualization, step-by-step mathematical derivations, and 6-tier operating health diagnostics.
- **Lab 05 (CLI Application — Preserved on `main`):** Interactive terminal-based analyzer and Matplotlib visualization tool focused on N-channel JFET self-bias circuits.

---

## 1. Quickstart & Installation

### Prerequisites
- Python 3.8+ (tested on Python 3.10 through 3.15)
- Standard web browser (Chrome, Firefox, Edge, Safari)

### Install Dependencies
Install all required packages from the repository root:
```powershell
py -m pip install -r requirements.txt
```

### Launch the Lab 06 Web Application
To start the interactive web application:
```powershell
py app.py
```
Open your browser and navigate to:
```text
http://127.0.0.1:5000
```

### Launch the Lab 05 Interactive CLI
To run the original terminal-based JFET self-bias analyzer:
```powershell
py main.py
```

### Run Automated Tests
Execute the full test suite (57 passing tests):
```powershell
py -m pytest -v
```

---

## 2. Lab 06: Multimodal Web Application Overview

The Lab 06 web app expands the analytical engine to support three FET families and all standard DC bias configurations:

### Supported FET Families & Topologies (EE01–EE09)

| Preset | Circuit Topology | FET Family | Conduction Physics & Equations | Active Parameters |
| :---: | :--- | :---: | :--- | :--- |
| **EE01** | Fixed Bias | N-Channel JFET | Shockley Law: $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$ | $V_{DD}, R_D, R_S=0, I_{DSS}, V_P, V_G$ |
| **EE02** | Self Bias | N-Channel JFET | Shockley Law + Source Degeneration: $V_{GS} = -I_D R_S$ | $V_{DD}, R_D, R_S, I_{DSS}, V_P$ |
| **EE03** | Voltage-Divider Bias | N-Channel JFET | Thevenin Divider + Shockley Quadratic Solver | $V_{DD}, R_D, R_S, I_{DSS}, V_P, R_1, R_2$ |
| **EE04** | Fixed Bias | N-Channel d-MOSFET | Dual-Mode Shockley (Enhancement & Depletion) | $V_{DD}, R_D, R_S=0, I_{DSS}, V_P, V_G$ |
| **EE05** | Self Bias | N-Channel d-MOSFET | Depletion-mode self-bias stabilization | $V_{DD}, R_D, R_S, I_{DSS}, V_P$ |
| **EE06** | Voltage-Divider Bias | N-Channel d-MOSFET | Enhancement-mode divider operation ($V_{GSQ} > 0$) | $V_{DD}, R_D, R_S, I_{DSS}, V_P, R_1, R_2$ |
| **EE07** | Fixed Bias | N-Channel e-MOSFET | Square-Law Model: $I_D = K(V_{GS} - V_T)^2$ | $V_{DD}, R_D, R_S=0, V_T, K, V_G$ |
| **EE08** | Voltage-Divider Bias | N-Channel e-MOSFET | Square-Law Divider + Quadratic Root Filtering | $V_{DD}, R_D, R_S, V_T, K, R_1, R_2$ |
| **EE09** | Feedback Bias | N-Channel e-MOSFET | Drain-to-Gate Self-Regulation: $V_{GS} = V_{DS}$ | $V_{DD}, R_D, R_S=0, V_T, K$ |

### Web Interface Capabilities
- **Dynamic Circuit Schematics:** Clean inline SVG circuit diagrams tailored for each topology.
- **1-Click Reference Presets:** Instantly load benchmarks EE01 through EE09.
- **Dual Visual Plots (SVG):**
  1. *Transfer Curve $\times$ Bias Line:* Shows Shockley / square-law curve, bias constraint line, and exact Q-point intersection $(V_{GSQ}, I_{DQ})$.
  2. *DC Load Line:* Shows drain characteristic load line with $V_{DSQ}$ and pinch-off / saturation boundary $V_{DS,\text{sat}}$.
- **Step-by-Step Mathematical Derivations:** Pedagogical equation breakdown detailing Thevenin voltages, quadratic coefficients ($A, B, C$), discriminant $\Delta$, root rejection reasoning, and node voltages.
- **6-Tier Operational Status Assessment:**
  - `SATURATION (SAFE)`: Full saturation / active channel; positive upper and lower headrooms.
  - `WARNING (OHMIC REGION)`: $V_{DSQ} < V_{DS,\text{sat}}$; channel acts as a resistor with no gain.
  - `WARNING (FORWARD-BIASED GATE)`: JFET with $V_{GS} > 0\text{ V}$; gate junction conducts.
  - `CUTOFF`: $V_{GS} \le V_P$ or $V_{GS} \le V_T$; device is non-conductive ($I_{DQ} = 0$).
  - `CRITICAL (UNPHYSICAL)`: $V_{DSQ} \le 0\text{ V}$; excessive resistor voltage drop.
  - `INVALID_INPUT`: Parameters violate physical bounds ($V_P \ge 0, I_{DSS} \le 0$, etc.).

---

## 3. Repository Folder Structure

```text
jfet-analyzer/
├── .gitignore                # Git exclusions (plots, caches, bytecode)
├── requirements.txt          # Python dependencies (numpy, matplotlib, flask)
├── app.py                    # Lab 06 Flask Web Application entry point
├── main.py                   # Lab 05 Interactive CLI entry point
├── src/
│   ├── __init__.py           # Package exports
│   ├── fet_calc.py           # Lab 06 Core engine (9 topologies, 3 FET families)
│   └── jfet_calc.py          # Lab 05 Core engine (JFET self-bias & plotting)
├── templates/
│   └── index.html            # Lab 06 Web UI dashboard template
├── static/
│   ├── app.js                # Frontend controller & dynamic SVG plotting
│   └── style.css             # Engineering dashboard theme styling
├── tests/
│   ├── test_fet.py           # Lab 06 comprehensive test suite (40 test instances)
│   ├── test_jfet.py          # Lab 05 JFET unit tests (11 test instances)
│   └── test_web_app.py       # Flask routes & API integration tests (6 test instances)
├── docs/
│   ├── lab6_validation.md    # Lab 06 Engineering Validation Report (EE01–EE09, limits, reflection)
│   ├── validation.md         # Lab 05 Automated test results & J1–J6 validation matrix
│   ├── design.md             # Lab 05 Functional requirements and Mermaid flowchart
│   ├── plan.md               # Lab 05 Implementation roadmap
│   ├── ideas.md              # Initial scope notes
│   └── reflection.md         # Lab 05 Development reflection
└── README.md                 # Complete project documentation
```

---

## 4. Preserved Lab 05 CLI Details

The command-line interface developed in Lab 05 remains fully functional on this branch and is preserved on `main`.

### Lab 05 Feature Summary
- **Strict Input Validation:** Enforces physical parameter rules ($I_{DSS} > 0$, $V_P < 0$, $V_{DD} > 0$, $R_D > 0$, $R_S \ge 0$) with informative error messages.
- **Shockley Transfer Characteristic:** Generates theoretical transfer curves across $[V_P, 0]$.
- **Zero-Bias & Self-Bias Solver:** Solves the quadratic self-bias equation and reliably filters the physical root in the range $V_P \le V_{GS} \le 0$.
- **Voltage Headroom Analysis:** Computes $V_S, V_D, V_{DS}$, Upper Headroom ($V_{DD} - V_D$), and Lower Headroom ($V_{DSQ} - (V_{GSQ} - V_P)$).
- **Matplotlib Export:** Automatically generates and saves `jfet_bias_plot.png` at 150 DPI.

### Sample CLI Session (Standard JFET Self-Bias)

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
