# System Design: `jfet-headroom-calc`

## 1. Functional Requirements
- **FR-01 (CLI Input & Validation):** รับค่าพารามิเตอร์ 5 ตัวผ่าน CLI ได้แก่ $I_{DSS}$ ($\text{mA}$), $V_P$ ($\text{V}$), $V_{DD}$ ($\text{V}$), $R_D$ ($\text{k}\Omega$) และ $R_S$ ($\text{k}\Omega$) พร้อมตรวจสอบ Strict Validation ($I_{DSS} > 0$, $V_P < 0$, $V_{DD} > 0$, $R_D > 0$, $R_S \ge 0$) หากไม่ผ่านให้แสดงข้อความ Error และหยุดการทำงานทันที
- **FR-02 (Shockley Transfer Curve):** คำนวณกระแสเดรน $I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$ ในช่วง $V_P \le V_{GS} \le 0$
- **FR-03 (Self-Bias Q-Point Solver):** คำนวณจุดทำงาน $(V_{GSQ}, I_{DQ})$ โดยแยกกรณี Zero-Bias ($R_S = 0 \implies V_{GSQ} = 0, I_{DQ} = I_{DSS}$) และกรณี Self-Bias ($R_S > 0$) ที่แก้สมการกำลังสองและคัดกรองเฉพาะ Physical Root ($V_P \le V_{GSQ} \le 0$ และ $0 \le I_{DQ} \le I_{DSS}$)
- **FR-04 (DC Node Voltages & Headroom):** คำนวณแรงดัน $V_{SQ} = I_{DQ} R_S$, $V_{DQ} = V_{DD} - I_{DQ} R_D$, $V_{DSQ} = V_{DQ} - V_{SQ}$, Upper Headroom ($V_{DD} - V_{DQ}$) และ Lower Headroom ($V_{DSQ} - (V_{GSQ} - V_P)$)
- **FR-05 (3-Tier Status Assessment):** ประเมินสถานะการทำงาน 3 ระดับ ได้แก่ `SATURATION (SAFE)`, `WARNING (OHMIC REGION)` และ `CRITICAL (UNPHYSICAL)`
- **FR-06 (Visualization & Export):** พล็อต Transfer Curve, Self-Bias Load Line, จุดทำงาน $Q$ และกล่องข้อความเตือน (กรณี `WARNING`/`CRITICAL`) บันทึกลงไฟล์ `jfet_bias_plot.png` (`dpi=150`) อัตโนมัติ และแสดงผลผ่าน `plt.show()`

## 2. Input / Output Contract
- **Inputs (Interactive CLI Prompts):**
  - `IDSS`: float, หน่วย $\text{mA}$ ($> 0$)
  - `VP`: float, หน่วย $\text{V}$ ($< 0$)
  - `VDD`: float, หน่วย $\text{V}$ ($> 0$)
  - `RD`: float, หน่วย $\text{k}\Omega$ ($> 0$)
  - `RS`: float, หน่วย $\text{k}\Omega$ ($\ge 0$)
- **Outputs:**
  - **Console Output:** แสดงค่า $V_{GSQ}$ ($\text{V}$), $I_{DQ}$ ($\text{mA}$), $V_{DQ}$ ($\text{V}$), $V_{SQ}$ ($\text{V}$), $V_{DSQ}$ ($\text{V}$), Upper Headroom ($\text{V}$), Lower Headroom ($\text{V}$) และสถานะการประเมิน (หรือข้อความ `ValueError` กรณี Input ผิดเงื่อนไข)
  - **File Output:** ไฟล์รูปภาพ `jfet_bias_plot.png` ในไดเรกทอรีหลักของโปรเจกต์

## 3. Acceptance Criteria (Mapped to Lab Test Cases J1–J6)
- **AC-01 (J1–J4 Normal & Zero-Bias):** เมื่อป้อนพารามิเตอร์ถูกต้อง (รวมถึง $R_S = 0$) โปรแกรมคำนวณ $(V_{GSQ}, I_{DQ}, V_{DSQ})$ ได้ตรงตามทฤษฎีโดยไม่เกิด `ZeroDivisionError` และมีสถานะ `SATURATION (SAFE)` เมื่อ `Lower Headroom >= 0`
- **AC-02 (J5 Saturation Boundary):** เมื่อ $V_{DD}$ ต่ำหรือ $R_D$ สูงจน `Lower Headroom < 0` แต่ $V_{DSQ} > 0$ โปรแกรมแจ้งสถานะ `WARNING (OHMIC REGION)` และหาก $V_{DSQ} \le 0$ แจ้ง `CRITICAL (UNPHYSICAL)` พร้อมขึ้นกรอบเตือนบนกราฟ
- **AC-03 (J6 Invalid Input):** เมื่อป้อน $V_P \ge 0$, $I_{DSS} \le 0$, $V_{DD} \le 0$, $R_D \le 0$ หรือ $R_S < 0$ โปรแกรมปฏิเสธการคำนวณ แจ้งข้อความ Error ชัดเจน และไม่สร้างไฟล์กราฟ

## 4. Architecture & Data Flow

```mermaid
flowchart TD
    subgraph Inputs ["1. CLI Inputs"]
        A["User Input via CLI:<br/>• IDSS (mA)<br/>• VP (V)<br/>• VDD (V)<br/>• RD (kΩ)<br/>• RS (kΩ)"]
    end

    subgraph Validation ["2. Strict Validation"]
        B{"Validation Check:<br/>IDSS > 0, VP < 0,<br/>VDD > 0, RD > 0,<br/>RS >= 0"}
        ERR["Raise ValueError / Display Error<br/>(Halt execution, no plot generated)"]
    end

    subgraph CurveGen ["3. Shockley Transfer Curve"]
        C["Generate V_GS Array [VP, 0]<br/>Compute ID = IDSS * (1 - V_GS / VP)^2"]
    end

    subgraph QSolver ["4. Q-Point Solver (Zero-Bias / Self-Bias)"]
        D{"Bias Condition:<br/>RS == 0 ?"}
        D_Zero["Zero-Bias Mode:<br/>V_GSQ = 0.0 V<br/>I_DQ = IDSS"]
        D_Self["Self-Bias Mode (RS > 0):<br/>Solve Quadratic Equation:<br/>V_GS = -ID * RS<br/>Filter Physical Root: VP <= V_GSQ <= 0"]
        D_Merge["Established Q-Point:<br/>(V_GSQ, I_DQ)"]
    end

    subgraph HeadroomCalc ["5. DC Node & Headroom Calculator"]
        E["Compute DC Node Voltages:<br/>• V_SQ = I_DQ * RS<br/>• V_DQ = VDD - I_DQ * RD<br/>• V_DSQ = V_DQ - V_SQ<br/>----------------------------------<br/>Compute Voltage Headroom:<br/>• Upper Headroom = VDD - V_DQ<br/>• Lower Headroom = V_DSQ - (V_GSQ - VP)"]
    end

    subgraph StatusEval ["6. 3-Tier Status Assessment"]
        F{"Evaluate Headroom & V_DSQ"}
        S_Crit["CRITICAL (UNPHYSICAL):<br/>V_DSQ <= 0 V"]
        S_Warn["WARNING (OHMIC REGION):<br/>V_DSQ > 0 V & Lower Headroom < 0 V"]
        S_Safe["SATURATION (SAFE):<br/>Lower Headroom >= 0 V"]
    end

    subgraph OutputViz ["7. Output Presentation & Matplotlib Export"]
        G["Console Summary Output:<br/>Display V_GSQ, I_DQ, V_DQ, V_SQ, V_DSQ,<br/>Headrooms, and Status"]
        H["Matplotlib Plot Engine:<br/>• Plot Shockley Transfer Curve<br/>• Plot Bias Load Line (RS > 0 or vertical RS = 0)<br/>• Highlight Q-Point Marker<br/>• Add Warning Box if Warning/Critical"]
        I["Export PNG File:<br/>Save to 'jfet_bias_plot.png' (dpi=150)"]
        J["Display Graph:<br/>plt.show()"]
    end

    A --> B
    B -- "Fail" --> ERR
    B -- "Pass" --> C
    B -- "Pass" --> D
    D -- "RS == 0" --> D_Zero
    D -- "RS > 0" --> D_Self
    D_Zero --> D_Merge
    D_Self --> D_Merge
    D_Merge --> E
    E --> F
    F -- "V_DSQ <= 0" --> S_Crit
    F -- "Lower < 0 & V_DSQ > 0" --> S_Warn
    F -- "Lower >= 0" --> S_Safe

    S_Crit --> G
    S_Warn --> G
    S_Safe --> G

    C --> H
    D_Merge --> H
    S_Crit -.-> H
    S_Warn -.-> H
    S_Safe -.-> H

    G --> H
    H --> I
    I --> J
```
