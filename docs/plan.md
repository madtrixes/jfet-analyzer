# Implementation Plan: `jfet-headroom-calc`

## Project Architecture & Structure

To ensure the project is easy to maintain, test, and complete within a single lab session, the repository adopts a clean, lightweight layout:

```text
jfet-analyzer/
├── docs/
│   ├── ideas.md              # Project scope, brainstorm, and AI review decisions
│   ├── design.md             # Functional requirements, specs, and Mermaid DFD
│   └── plan.md               # Step-by-step implementation plan (this document)
├── src/
│   ├── __init__.py           # Package marker
│   └── jfet_calc.py          # Core modules: validation, calculations, solver, & plotting
├── main.py                   # CLI entry point (interactive user prompt & workflow driver)
├── requirements.txt          # Dependencies (numpy, matplotlib)
└── tests/                    # (Optional/Verification) Automated verification test script
    └── test_jfet.py
```

---

## Milestone 1 (Step 5): Input Validation, Shockley Curve, and Base Plot

**Objective:** Implement strict CLI input validation, Shockley transfer curve calculation, and base Matplotlib visualization.

### Step 1.1: Project Setup & Environment
- Create `requirements.txt` specifying `numpy>=1.20.0` and `matplotlib>=3.4.0`.
- Initialize `src/__init__.py` and skeleton `src/jfet_calc.py`.

### Step 1.2: Strict Input Validation Module
- Implement `validate_inputs(idss: float, vp: float, vdd: float, rd: float, rs: float) -> None`:
  - Enforce engineering rules:
    - $I_{DSS} > 0$ (Drain saturation current must be strictly positive, mA)
    - $V_P < 0$ (Pinch-off voltage for N-channel JFET must be strictly negative, V)
    - $V_{DD} > 0$ (Supply voltage must be strictly positive, V)
    - $R_D > 0$ (Drain resistor must be strictly positive, k$\Omega$)
    - $R_S \ge 0$ (Source resistor must be non-negative, k$\Omega$)
  - If any condition is violated, raise `ValueError` with clear descriptive message.
  - Verification: Run against Test Case J6 invalid inputs ($V_P \ge 0, I_{DSS} \le 0, \dots$) to confirm immediate halt without plotting.

### Step 1.3: Shockley Transfer Curve Calculation
- Implement `calculate_transfer_curve(idss: float, vp: float, num_points: int = 200) -> tuple[np.ndarray, np.ndarray]`:
  - Generate $V_{GS}$ linearly spaced from $V_P$ to $0\text{ V}$.
  - Compute drain current using Shockley's equation:
    $$I_D = I_{DSS} \left(1 - \frac{V_{GS}}{V_P}\right)^2$$
  - Verification: At $V_{GS} = V_P \implies I_D = 0\text{ mA}$; at $V_{GS} = 0 \implies I_D = I_{DSS}\text{ mA}$.

### Step 1.4: Base Transfer Curve Plotting & CLI Integration
- Implement basic plot function `plot_base_curve(vgs_vals, id_vals, vp, idss)`.
- Configure labeled axes: $V_{GS}\text{ (V)}$ on x-axis, $I_D\text{ (mA)}$ on y-axis, grid, and title.
- Implement CLI input prompts in `main.py` to collect the 5 inputs with type casting (`float`), validate them, compute curve, and render the initial plot.

### Milestone 1 Acceptance Check
- [x] Case J6 rejection: Program rejects invalid inputs with friendly error message and cleanly terminates.
- [x] Curve accuracy: Shockley curve is rendered smoothly between $V_P$ and $0\text{ V}$ with correct boundary values.

---

## Milestone 2 (Step 6): Self-Bias Q-Point Solver, Headroom, 3-Tier Status, and Plot Export

**Objective:** Implement the Q-point solver (handling $R_S=0$ zero-bias and $R_S > 0$ quadratic roots), DC node voltages, upper/lower headroom, 3-tier status assessment, full plot overlays (bias line, Q-point marker, warning annotations), and PNG export.

### Step 2.1: Self-Bias & Zero-Bias Q-Point Solver
- Implement `solve_q_point(idss: float, vp: float, rs: float) -> tuple[float, float]`:
  - **Edge Case ($R_S = 0$, Zero-Bias):**
    - $V_{GSQ} = 0.0\text{ V}$
    - $I_{DQ} = I_{DSS}$
    - Prevents `ZeroDivisionError`.
  - **General Case ($R_S > 0$, Self-Bias):**
    - Substitute $V_{GS} = -I_D R_S$ into Shockley equation:
      $$I_D = I_{DSS} \left(1 + \frac{I_D R_S}{V_P}\right)^2 = I_{DSS} \left(1 + \frac{2 R_S}{V_P} I_D + \frac{R_S^2}{V_P^2} I_D^2\right)$$
    - Rearrange to standard quadratic form $A \cdot I_D^2 + B \cdot I_D + C = 0$:
      $$A = \frac{I_{DSS} R_S^2}{V_P^2}, \quad B = \frac{2 I_{DSS} R_S}{V_P} - 1, \quad C = I_{DSS}$$
    - Solve for roots using quadratic formula:
      $$I_{D1, D2} = \frac{-B \pm \sqrt{B^2 - 4AC}}{2A}$$
    - Select Physical Root satisfying:
      $$0 \le I_{DQ} \le I_{DSS} \quad \text{and} \quad V_P \le V_{GSQ} = -I_{DQ} R_S \le 0$$

### Step 2.2: DC Node Voltages & Headroom Calculator
- Implement `calculate_dc_bias_and_headroom(idss, vp, vdd, rd, rs, vgsq, idq) -> dict`:
  - Source voltage: $V_{SQ} = I_{DQ} \times R_S$
  - Drain voltage: $V_{DQ} = V_{DD} - I_{DQ} \times R_D$
  - Drain-to-Source voltage: $V_{DSQ} = V_{DQ} - V_{SQ}$
  - Upper Headroom: $\text{Headroom}_{\text{upper}} = V_{DD} - V_{DQ}$
  - Lower Headroom: $\text{Headroom}_{\text{lower}} = V_{DSQ} - (V_{GSQ} - V_P)$

### Step 2.3: 3-Tier Status Assessment
- Implement `assess_status(vdsq: float, lower_headroom: float) -> str`:
  - **Tier 1 - SATURATION (SAFE):** $\text{Lower Headroom} \ge 0\text{ V}$
  - **Tier 2 - WARNING (OHMIC REGION):** $\text{Lower Headroom} < 0\text{ V}$ and $V_{DSQ} > 0\text{ V}$
  - **Tier 3 - CRITICAL (UNPHYSICAL):** $V_{DSQ} \le 0\text{ V}$

### Step 2.4: Console Reporting & Visual Overlays with PNG Export
- Implement console summary formatter:
  - Print tabular or formatted key-value pairs: $V_{GSQ}$, $I_{DQ}$, $V_{DQ}$, $V_{SQ}$, $V_{DSQ}$, Upper Headroom, Lower Headroom, and Operating Status.
- Enhance plotting function in `src/jfet_calc.py`:
  - **Bias Line Overlay:**
    - If $R_S > 0$: plot load line $I_D = -V_{GS} / R_S$ starting at origin $(0, 0)$ down to $V_P$.
    - If $R_S = 0$: plot vertical dashed line at $V_{GS} = 0$ up to $I_{DSS}$.
  - **Q-Point Highlight:**
    - Plot prominent marker at $(V_{GSQ}, I_{DQ})$ with coordinate label.
  - **Status Annotation Box:**
    - If status is `WARNING (OHMIC REGION)` or `CRITICAL (UNPHYSICAL)`, draw highlighted annotation box (orange/red background) detailing headroom deficit.
  - **Export & Show:**
    - Save figure to `jfet_bias_plot.png` with `dpi=150` before invoking `plt.show()`.

### Step 2.5: Full Verification against Lab Test Cases J1–J6
- Execute end-to-end tests:
  - **J1–J3:** Normal self-bias configurations verify correct physical root, positive lower headroom, and `SATURATION (SAFE)` status.
  - **J4:** Zero-bias ($R_S = 0$) verifies $V_{GSQ} = 0\text{ V}$, $I_{DQ} = I_{DSS}$, and no division-by-zero crashes.
  - **J5:** Saturation boundary / low $V_{DD}$ / high $R_D$ verifies trigger of `WARNING (OHMIC REGION)` or `CRITICAL (UNPHYSICAL)` and visual warning box on plot.
  - **J6:** Invalid input validation cleanly rejects without plotting.

---

## Summary Checklist for Development

| Item | Milestone | Description | Expected Output |
| :--- | :--- | :--- | :--- |
| **M1-1** | Milestone 1 | Input validation function | Validates parameters; raises `ValueError` on bad inputs |
| **M1-2** | Milestone 1 | Shockley equation curve generator | Generates $V_{GS}$ and $I_D$ arrays over $[V_P, 0]$ |
| **M1-3** | Milestone 1 | Initial CLI & transfer curve plot | Visualizes curve with Matplotlib |
| **M2-1** | Milestone 2 | Q-point quadratic solver | Resolves physical root for $R_S > 0$ and handles $R_S = 0$ |
| **M2-2** | Milestone 2 | DC node & headroom calculator | Computes $V_S, V_D, V_{DS}$, Upper & Lower Headroom |
| **M2-3** | Milestone 2 | 3-tier status evaluation | Outputs `SAFE`, `WARNING`, or `CRITICAL` |
| **M2-4** | Milestone 2 | Load line & Q-point plot overlay | Draws load line, Q-point marker, and warning box |
| **M2-5** | Milestone 2 | PNG export & test case validation | Exports `jfet_bias_plot.png` (`dpi=150`) and passes J1–J6 |
