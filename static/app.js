/**
 * Lab 06: FET Bias & Q-Point Analyzer Frontend Controller
 * Supports JFET, d-MOSFET, e-MOSFET across 9 topologies (EE01-EE09).
 */

// Global Application State
const state = {
  device: "jfet",
  bias: "fixed",
  caseId: "EE01",
  params: {
    vdd: 15.0,
    rd: 1.0,
    rs: 0.0,
    idss: 8.0,
    vp: -4.0,
    vg: -1.0,
  },
  theme: localStorage.getItem("fet_theme") || "dark",
  debounceTimer: null,
  lastResult: null,
};

// Preset lookup helper
function findPreset(device, bias) {
  if (!window.REFERENCE_PRESETS) return null;
  for (const [key, preset] of Object.entries(window.REFERENCE_PRESETS)) {
    if (preset.device === device && preset.bias === bias) {
      return preset;
    }
  }
  return null;
}

// Format number with precision
function fmt(val, decimals = 3) {
  if (val === undefined || val === null || isNaN(val)) return "--";
  return Number(val).toFixed(decimals);
}

// Theme handling
function initTheme() {
  const isDark = state.theme === "dark";
  document.documentElement.classList.toggle("dark", isDark);
  document.documentElement.classList.toggle("light-mode", !isDark);
  updateThemeIcons(isDark);

  const themeBtn = document.getElementById("themeToggleBtn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      state.theme = state.theme === "dark" ? "light" : "dark";
      localStorage.setItem("fet_theme", state.theme);
      const nowDark = state.theme === "dark";
      document.documentElement.classList.toggle("dark", nowDark);
      document.documentElement.classList.toggle("light-mode", !nowDark);
      updateThemeIcons(nowDark);
      if (state.lastResult) {
        renderCharts(state.lastResult);
      }
    });
  }
}

function updateThemeIcons(isDark) {
  const sunIcon = document.getElementById("sunIcon");
  const moonIcon = document.getElementById("moonIcon");
  if (sunIcon && moonIcon) {
    if (isDark) {
      sunIcon.classList.remove("hidden");
      moonIcon.classList.add("hidden");
    } else {
      sunIcon.classList.add("hidden");
      moonIcon.classList.remove("hidden");
    }
  }
}

// Setup device buttons
function initDeviceButtons() {
  const buttons = document.querySelectorAll(".device-btn");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const selected = btn.getAttribute("data-device");
      if (selected === state.device) return;

      state.device = selected;

      // Update button styling
      buttons.forEach((b) => {
        b.className =
          "device-btn py-1.5 px-2 rounded-md transition text-center text-slate-400 hover:text-slate-200";
      });
      btn.className =
        "device-btn py-1.5 px-2 rounded-md transition text-center font-semibold bg-cyan-500/20 text-cyan-300 border border-cyan-500/40";

      // Re-populate valid bias topologies for this device
      updateBiasTopologyOptions();
    });
  });
}

// Bias names map
const BIAS_LABELS = {
  fixed: "Fixed Bias",
  self: "Self Bias",
  divider: "Voltage-Divider",
  feedback: "Feedback Bias",
};

// Update bias topology buttons dynamically
function updateBiasTopologyOptions() {
  const container = document.getElementById("biasTopologyContainer");
  if (!container || !window.SUPPORTED_TOPOLOGIES) return;

  const validBiases = window.SUPPORTED_TOPOLOGIES[state.device] || [];
  const countLabel = document.getElementById("topologyCount");
  if (countLabel) {
    countLabel.textContent = `${validBiases.length} valid topologies`;
  }

  // If current bias is not supported in the new device, default to first valid
  if (!validBiases.includes(state.bias)) {
    state.bias = validBiases[0] || "fixed";
  }

  container.innerHTML = "";
  validBiases.forEach((bias) => {
    const preset = findPreset(state.device, bias);
    const caseId = preset ? preset.case_id : "CUSTOM";
    const isSelected = bias === state.bias;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = isSelected
      ? "bias-btn flex items-center justify-between p-2 rounded-lg text-xs font-semibold bg-cyan-500/15 text-cyan-300 border border-cyan-500/40 transition"
      : "bias-btn flex items-center justify-between p-2 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 border border-slate-800 transition";

    btn.innerHTML = `
      <span>${BIAS_LABELS[bias] || bias}</span>
      <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-900 border border-slate-700 ${isSelected ? "text-cyan-300 border-cyan-500/40" : "text-slate-400"}">${caseId}</span>
    `;

    btn.addEventListener("click", () => {
      if (state.bias === bias) return;
      state.bias = bias;
      loadReferencePreset();
    });

    container.appendChild(btn);
  });

  loadReferencePreset();
}

// Load exact parameters from reference preset
function loadReferencePreset() {
  const preset = findPreset(state.device, state.bias);
  if (preset) {
    state.caseId = preset.case_id;
    state.params = JSON.parse(JSON.stringify(preset.params));
  }

  // Update Case Badges
  const activeBadge = document.getElementById("activePresetBadge");
  if (activeBadge) {
    activeBadge.textContent = `Preset: ${state.caseId}`;
  }

  const deviceTag = document.getElementById("deviceTag");
  if (deviceTag) {
    deviceTag.textContent = `${state.caseId} · ${state.device.toUpperCase()} ${BIAS_LABELS[state.bias] || state.bias}`;
  }

  const schematicLabel = document.getElementById("schematicTopologyLabel");
  if (schematicLabel) {
    schematicLabel.textContent = `${state.device.toUpperCase()} · ${BIAS_LABELS[state.bias] || state.bias}`;
  }

  // Highlight selected bias button
  const buttons = document.querySelectorAll(".bias-btn");
  buttons.forEach((btn) => {
    const isCurrent = btn.textContent.includes(BIAS_LABELS[state.bias]);
    btn.className = isCurrent
      ? "bias-btn flex items-center justify-between p-2 rounded-lg text-xs font-semibold bg-cyan-500/15 text-cyan-300 border border-cyan-500/40 transition"
      : "bias-btn flex items-center justify-between p-2 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 border border-slate-800 transition";
  });

  // Toggle visibility of parameters
  updateParamVisibility();

  // Populate inputs with current params
  syncInputsWithState();

  // Request analysis
  debouncedAnalyze();
}

// Visibility of parameter inputs based on device & bias
function updateParamVisibility() {
  const groups = document.querySelectorAll(".param-group");
  groups.forEach((group) => {
    const param = group.getAttribute("data-param");
    let visible = true;

    if (param === "r1" || param === "r2") {
      visible = state.bias === "divider";
    } else if (param === "vg") {
      visible = state.bias === "fixed";
    } else if (param === "idss" || param === "vp") {
      visible = state.device === "jfet" || state.device === "dmosfet";
    } else if (param === "vt" || param === "k") {
      visible = state.device === "emosfet";
    } else if (param === "rs") {
      // RS is valid in all, but in fixed bias it is often 0
      visible = true;
    }

    group.style.display = visible ? "block" : "none";
  });
}

// Populate UI form inputs from state.params
function syncInputsWithState() {
  const paramKeys = ["vdd", "rd", "rs", "vg", "r1", "r2", "idss", "vp", "vt", "k"];
  paramKeys.forEach((key) => {
    if (state.params[key] !== undefined) {
      const numInput = document.getElementById(`num_${key}`);
      const slider = document.getElementById(`slider_${key}`);
      if (numInput) numInput.value = state.params[key];
      if (slider) slider.value = state.params[key];
    }
  });
}

// Hook up synced sliders and number inputs
function initParamInputs() {
  const paramKeys = ["vdd", "rd", "rs", "vg", "r1", "r2", "idss", "vp", "vt", "k"];

  paramKeys.forEach((key) => {
    const numInput = document.getElementById(`num_${key}`);
    const slider = document.getElementById(`slider_${key}`);

    if (numInput && slider) {
      // Number input changed
      numInput.addEventListener("input", () => {
        const val = parseFloat(numInput.value);
        if (!isNaN(val)) {
          slider.value = val;
          state.params[key] = val;
          debouncedAnalyze();
        }
      });

      // Slider changed
      slider.addEventListener("input", () => {
        const val = parseFloat(slider.value);
        numInput.value = val;
        state.params[key] = val;
        debouncedAnalyze();
      });
    }
  });

  // Reset preset button
  const resetBtn = document.getElementById("resetPresetBtn");
  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      loadReferencePreset();
    });
  }
}

// Debounced execution
function debouncedAnalyze() {
  if (state.debounceTimer) {
    clearTimeout(state.debounceTimer);
  }
  state.debounceTimer = setTimeout(() => {
    triggerAnalyze();
  }, 60);
}

// Fetch analysis from backend
async function triggerAnalyze() {
  const payload = {
    device: state.device,
    bias: state.bias,
    params: {
      ...state.params,
      case_id: state.caseId,
    },
  };

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      renderErrorState(errData.message || errData.error || "Calculation failed.");
      return;
    }

    const data = await response.json();
    state.lastResult = data;
    renderResults(data);
  } catch (err) {
    renderErrorState(err.message || "Network error communicating with analyzer.");
  }
}

// Render error state
function renderErrorState(msg) {
  const banner = document.getElementById("statusBanner");
  const dot = document.getElementById("statusDot");
  const title = document.getElementById("statusTitle");
  const modelBadge = document.getElementById("validModelBadge");
  const desc = document.getElementById("statusMessage");

  if (banner) {
    banner.className =
      "app-card rounded-xl p-4 transition-all flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 status-pill-crit";
  }
  if (dot) dot.className = "w-3.5 h-3.5 rounded-full bg-rose-500 animate-pulse-glow flex-shrink-0 mt-0.5 sm:mt-0";
  if (title) title.textContent = "INVALID / ERROR";
  if (modelBadge) {
    modelBadge.className = "text-[10px] font-mono px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300";
    modelBadge.textContent = "INVALID";
  }
  if (desc) desc.textContent = msg;
}

// Render normal/evaluated results
function renderResults(data) {
  renderStatusBanner(data);
  renderKPIs(data);
  renderCharts(data);
  renderSchematic(data);
  renderDerivations(data);
}

// Render Status Banner Pill
function renderStatusBanner(data) {
  const banner = document.getElementById("statusBanner");
  const dot = document.getElementById("statusDot");
  const title = document.getElementById("statusTitle");
  const modelBadge = document.getElementById("validModelBadge");
  const desc = document.getElementById("statusMessage");

  if (!banner) return;

  const status = data.status || "UNKNOWN";
  let pillClass = "status-pill-safe";
  let dotColor = "bg-emerald-500";
  let badgeColor = "bg-emerald-500/20 text-emerald-300";
  let badgeText = "MODEL VALID";

  if (status.includes("SATURATION")) {
    pillClass = "status-pill-safe";
    dotColor = "bg-emerald-500";
    badgeColor = "bg-emerald-500/20 text-emerald-300";
    badgeText = "SATURATION (SAFE)";
  } else if (status.includes("OHMIC")) {
    pillClass = "status-pill-warn";
    dotColor = "bg-amber-500";
    badgeColor = "bg-amber-500/20 text-amber-300";
    badgeText = "OHMIC / TRIODE";
  } else if (status.includes("FORWARD-BIASED")) {
    pillClass = "status-pill-warn";
    dotColor = "bg-amber-500";
    badgeColor = "bg-amber-500/20 text-amber-300";
    badgeText = "FORWARD GATE BIAS";
  } else if (status.includes("CUTOFF")) {
    pillClass = "status-pill-cutoff";
    dotColor = "bg-sky-500";
    badgeColor = "bg-sky-500/20 text-sky-300";
    badgeText = "CUTOFF";
  } else {
    // Unphysical or Invalid
    pillClass = "status-pill-crit";
    dotColor = "bg-rose-500";
    badgeColor = "bg-rose-500/20 text-rose-300";
    badgeText = "UNPHYSICAL / ERROR";
  }

  banner.className = `app-card rounded-xl p-4 transition-all flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 ${pillClass}`;
  if (dot) dot.className = `w-3.5 h-3.5 rounded-full ${dotColor} animate-pulse-glow flex-shrink-0 mt-0.5 sm:mt-0`;
  if (title) title.textContent = status;
  if (modelBadge) {
    modelBadge.className = `text-[10px] font-mono px-1.5 py-0.5 rounded ${badgeColor}`;
    modelBadge.textContent = badgeText;
  }
  if (desc) desc.textContent = data.message || "";
}

// Render Compact KPI Cards
function renderKPIs(data) {
  const setTxt = (id, txt) => {
    const el = document.getElementById(id);
    if (el) el.textContent = txt;
  };

  setTxt("kpi_idq", fmt(data.idq, 3));
  setTxt("kpi_vgsq", fmt(data.vgsq, 3));
  setTxt("kpi_vdsq", fmt(data.vdsq, 3));
  setTxt("kpi_vd", `${fmt(data.vd, 2)} V`);
  setTxt("kpi_vg", `${fmt(data.vg, 2)} V`);
  setTxt("kpi_vs", `${fmt(data.vs, 2)} V`);
  setTxt("kpi_upper_headroom", fmt(data.upper_headroom, 3));
  setTxt("kpi_lower_headroom", fmt(data.lower_headroom, 3));
  setTxt("kpi_vdssat", fmt(data.vds_sat, 2));
}

// Render Plotly Charts (Plot A and Plot B)
function renderCharts(data) {
  if (typeof Plotly === "undefined") return;

  const isDark = state.theme === "dark";
  const paperColor = isDark ? "#111827" : "#ffffff";
  const plotColor = isDark ? "#111827" : "#ffffff";
  const textColor = isDark ? "#94a3b8" : "#475569";
  const gridColor = isDark ? "rgba(51, 65, 85, 0.4)" : "rgba(226, 232, 240, 0.8)";
  const zeroLineColor = isDark ? "#475569" : "#94a3b8";

  const curves = data.curves || {
    transfer: { vgs: [], id: [] },
    bias: { vgs: [], id: [] },
    load_line: { vds: [], id: [] },
  };

  // --- Plot A: Transfer Curve × Bias Line ---
  const traceTransfer = {
    x: curves.transfer.vgs,
    y: curves.transfer.id,
    type: "scatter",
    mode: "lines",
    name: "Transfer Curve ID(VGS)",
    line: { color: "#06b6d4", width: 2.5 },
    hovertemplate: "VGS: %{x:.3f} V<br>ID: %{y:.3f} mA<extra></extra>",
  };

  const traceBias = {
    x: curves.bias.vgs,
    y: curves.bias.id,
    type: "scatter",
    mode: "lines",
    name: "DC Bias Line",
    line: {
      color: "#f59e0b",
      width: 2.2,
      dash: curves.bias.vgs.length === 2 && curves.bias.vgs[0] === curves.bias.vgs[1] ? "dash" : "solid",
    },
    hovertemplate: "Bias Line<br>VGS: %{x:.3f} V<br>ID: %{y:.3f} mA<extra></extra>",
  };

  const traceQPointA = {
    x: [data.vgsq],
    y: [data.idq],
    type: "scatter",
    mode: "markers+text",
    name: "Q-Point",
    text: [`  Q (${fmt(data.vgsq, 2)}V, ${fmt(data.idq, 2)}mA)`],
    textposition: "top right",
    textfont: {
      family: "JetBrains Mono",
      size: 11,
      color: "#f8fafc",
    },
    marker: {
      color: "#10b981",
      size: 11,
      line: { color: "#ffffff", width: 2 },
    },
    hovertemplate: "Q-Point<br>VGSQ: %{x:.3f} V<br>IDQ: %{y:.3f} mA<extra></extra>",
  };

  const layoutA = {
    paper_bgcolor: paperColor,
    plot_bgcolor: plotColor,
    font: { family: "Inter, sans-serif", size: 11, color: textColor },
    margin: { l: 45, r: 20, t: 25, b: 40 },
    showlegend: true,
    legend: {
      orientation: "h",
      x: 0,
      y: 1.15,
      font: { size: 10, color: textColor },
    },
    xaxis: {
      title: { text: "VGS (V)", font: { size: 11, color: textColor } },
      gridcolor: gridColor,
      zerolinecolor: zeroLineColor,
      tickfont: { family: "JetBrains Mono", size: 10 },
    },
    yaxis: {
      title: { text: "ID (mA)", font: { size: 11, color: textColor } },
      gridcolor: gridColor,
      zerolinecolor: zeroLineColor,
      tickfont: { family: "JetBrains Mono", size: 10 },
    },
    hovermode: "closest",
  };

  Plotly.react("plotTransfer", [traceTransfer, traceBias, traceQPointA], layoutA, {
    responsive: true,
    displayModeBar: false,
  });

  // --- Plot B: DC Drain Load Line ---
  const traceLoadLine = {
    x: curves.load_line.vds,
    y: curves.load_line.id,
    type: "scatter",
    mode: "lines",
    name: "Drain Load Line",
    line: { color: "#6366f1", width: 2.5 },
    hovertemplate: "VDS: %{x:.3f} V<br>ID: %{y:.3f} mA<extra></extra>",
  };

  const traceQPointB = {
    x: [data.vdsq],
    y: [data.idq],
    type: "scatter",
    mode: "markers+text",
    name: "Q-Point",
    text: [`  Q (${fmt(data.vdsq, 2)}V, ${fmt(data.idq, 2)}mA)`],
    textposition: "top right",
    textfont: {
      family: "JetBrains Mono",
      size: 11,
      color: "#f8fafc",
    },
    marker: {
      color: "#10b981",
      size: 11,
      line: { color: "#ffffff", width: 2 },
    },
    hovertemplate: "Q-Point<br>VDSQ: %{x:.3f} V<br>IDQ: %{y:.3f} mA<extra></extra>",
  };

  const dataB = [traceLoadLine, traceQPointB];

  // Saturation boundary line (VDS_sat)
  if (data.vds_sat > 0) {
    const maxId = curves.load_line.id.length ? Math.max(...curves.load_line.id) : 10;
    const traceSat = {
      x: [data.vds_sat, data.vds_sat],
      y: [0, maxId],
      type: "scatter",
      mode: "lines",
      name: `VDS,sat (${fmt(data.vds_sat, 2)}V)`,
      line: { color: "#e11d48", width: 1.8, dash: "dot" },
      hoverinfo: "name",
    };
    dataB.push(traceSat);
  }

  const layoutB = {
    paper_bgcolor: paperColor,
    plot_bgcolor: plotColor,
    font: { family: "Inter, sans-serif", size: 11, color: textColor },
    margin: { l: 45, r: 20, t: 25, b: 40 },
    showlegend: true,
    legend: {
      orientation: "h",
      x: 0,
      y: 1.15,
      font: { size: 10, color: textColor },
    },
    xaxis: {
      title: { text: "VDS (V)", font: { size: 11, color: textColor } },
      gridcolor: gridColor,
      zerolinecolor: zeroLineColor,
      tickfont: { family: "JetBrains Mono", size: 10 },
    },
    yaxis: {
      title: { text: "ID (mA)", font: { size: 11, color: textColor } },
      gridcolor: gridColor,
      zerolinecolor: zeroLineColor,
      tickfont: { family: "JetBrains Mono", size: 10 },
    },
    hovermode: "closest",
  };

  Plotly.react("plotLoadLine", dataB, layoutB, {
    responsive: true,
    displayModeBar: false,
  });
}

// Render dynamic Inline SVG Circuit Schematic
function renderSchematic(data) {
  // 1. Update text callouts
  const vddVal = state.params.vdd !== undefined ? state.params.vdd : 15.0;
  const rdVal = state.params.rd !== undefined ? state.params.rd : 1.0;
  const rsVal = state.params.rs !== undefined ? state.params.rs : 0.0;

  const txtVdd = document.getElementById("svg_txt_vdd");
  if (txtVdd) txtVdd.textContent = `VDD=${fmt(vddVal, 1)}V`;

  const txtRd = document.getElementById("svg_txt_rd");
  if (txtRd) txtRd.textContent = `RD ${fmt(rdVal, 2)}k`;

  const txtRs = document.getElementById("svg_txt_rs");
  if (txtRs) txtRs.textContent = `RS ${fmt(rsVal, 2)}k`;

  const txtVd = document.getElementById("svg_txt_vd");
  if (txtVd) txtVd.textContent = `VD=${fmt(data.vd, 2)}V`;

  const txtVg = document.getElementById("svg_txt_vg");
  if (txtVg) txtVg.textContent = `VG=${fmt(data.vg, 2)}V`;

  const txtVs = document.getElementById("svg_txt_vs");
  if (txtVs) txtVs.textContent = `VS=${fmt(data.vs, 2)}V`;

  // 2. Render Transistor Symbol (JFET, d-MOSFET, or e-MOSFET)
  const transGroup = document.getElementById("svgTransistorGroup");
  if (transGroup) {
    if (state.device === "jfet") {
      // JFET: Drain lead, Source lead, Channel bar, Gate lead with inward arrow
      transGroup.innerHTML = `
        <!-- JFET Drain Lead -->
        <line x1="280" y1="140" x2="280" y2="155" class="schematic-wire" />
        <line x1="280" y1="155" x2="260" y2="155" class="schematic-wire" />
        <!-- JFET Source Lead -->
        <line x1="260" y1="205" x2="280" y2="205" class="schematic-wire" />
        <line x1="280" y1="205" x2="280" y2="220" class="schematic-wire" />
        <!-- JFET Channel Bar -->
        <line x1="260" y1="150" x2="260" y2="210" stroke="#38bdf8" stroke-width="3.5" stroke-linecap="round" />
        <!-- JFET Gate Lead with Inward Arrow -->
        <line x1="240" y1="180" x2="260" y2="180" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#arrow-in)" />
        <text x="238" y="148" class="schematic-text font-semibold" style="fill: #38bdf8;">N-JFET</text>
      `;
    } else if (state.device === "dmosfet") {
      // d-MOSFET: Solid channel, Gate plate with dielectric gap, substrate lead with arrow
      transGroup.innerHTML = `
        <!-- d-MOSFET Drain Lead -->
        <line x1="280" y1="140" x2="280" y2="155" class="schematic-wire" />
        <line x1="280" y1="155" x2="262" y2="155" class="schematic-wire" />
        <!-- d-MOSFET Source Lead -->
        <line x1="262" y1="205" x2="280" y2="205" class="schematic-wire" />
        <line x1="280" y1="205" x2="280" y2="220" class="schematic-wire" />
        <!-- Solid Channel Bar (Depletion) -->
        <line x1="262" y1="150" x2="262" y2="210" stroke="#a855f7" stroke-width="3.5" stroke-linecap="round" />
        <!-- Gate Plate (with dielectric gap) -->
        <line x1="250" y1="154" x2="250" y2="206" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" />
        <line x1="240" y1="180" x2="250" y2="180" class="schematic-wire" />
        <!-- Substrate Lead connected to Source with Inward Arrow -->
        <line x1="262" y1="180" x2="274" y2="180" stroke="#a855f7" stroke-width="1.8" />
        <line x1="274" y1="180" x2="274" y2="205" stroke="#a855f7" stroke-width="1.8" />
        <line x1="274" y1="180" x2="262" y2="180" stroke="#a855f7" stroke-width="1.8" marker-end="url(#arrow-in)" />
        <text x="230" y="146" class="schematic-text font-semibold" style="fill: #a855f7;">d-MOSFET</text>
      `;
    } else {
      // e-MOSFET: 3 segmented channel bars, Gate plate with dielectric gap
      transGroup.innerHTML = `
        <!-- e-MOSFET Drain Lead -->
        <line x1="280" y1="140" x2="280" y2="155" class="schematic-wire" />
        <line x1="280" y1="155" x2="262" y2="155" class="schematic-wire" />
        <!-- e-MOSFET Source Lead -->
        <line x1="262" y1="205" x2="280" y2="205" class="schematic-wire" />
        <line x1="280" y1="205" x2="280" y2="220" class="schematic-wire" />
        <!-- 3 Segmented Dashed Channel Bars (Enhancement) -->
        <line x1="262" y1="152" x2="262" y2="166" stroke="#10b981" stroke-width="3.5" stroke-linecap="round" />
        <line x1="262" y1="173" x2="262" y2="187" stroke="#10b981" stroke-width="3.5" stroke-linecap="round" />
        <line x1="262" y1="194" x2="262" y2="208" stroke="#10b981" stroke-width="3.5" stroke-linecap="round" />
        <!-- Gate Plate (dielectric gap) -->
        <line x1="250" y1="152" x2="250" y2="208" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" />
        <line x1="240" y1="180" x2="250" y2="180" class="schematic-wire" />
        <!-- Substrate Lead connected to Source with Inward Arrow -->
        <line x1="262" y1="180" x2="274" y2="180" stroke="#10b981" stroke-width="1.8" />
        <line x1="274" y1="180" x2="274" y2="205" stroke="#10b981" stroke-width="1.8" />
        <line x1="274" y1="180" x2="262" y2="180" stroke="#10b981" stroke-width="1.8" marker-end="url(#arrow-in)" />
        <text x="230" y="146" class="schematic-text font-semibold" style="fill: #10b981;">e-MOSFET</text>
      `;
    }
  }

  // 3. Render Gate Circuit Branch (Divider, Fixed, Self, Feedback)
  const gateBranch = document.getElementById("svgGateBranch");
  if (!gateBranch) return;

  if (state.bias === "divider") {
    const r1 = state.params.r1 !== undefined ? state.params.r1 : 400.0;
    const r2 = state.params.r2 !== undefined ? state.params.r2 : 100.0;
    gateBranch.innerHTML = `
      <!-- Wire from VDD rail (80..380) down to R1 at X=120 -->
      <line x1="120" y1="40" x2="120" y2="70" class="schematic-wire" />
      <circle cx="120" cy="40" r="3.5" class="schematic-node" />
      <!-- Resistor R1 -->
      <rect x="112" y="70" width="16" height="40" rx="2" class="schematic-resistor" />
      <text x="56" y="94" class="schematic-text">R1 ${fmt(r1, 1)}k</text>
      <line x1="120" y1="110" x2="120" y2="180" class="schematic-wire" />
      <circle cx="120" cy="180" r="3.5" class="schematic-node" />
      <!-- Wire to Gate Node -->
      <line x1="120" y1="180" x2="180" y2="180" class="schematic-wire" />
      <!-- Resistor R2 -->
      <line x1="120" y1="180" x2="120" y2="220" class="schematic-wire" />
      <rect x="112" y="220" width="16" height="40" rx="2" class="schematic-resistor" />
      <text x="56" y="244" class="schematic-text">R2 ${fmt(r2, 1)}k</text>
      <line x1="120" y1="260" x2="120" y2="300" class="schematic-wire" />
      <!-- Ground for Divider -->
      <g transform="translate(120, 300)">
        <line x1="0" y1="0" x2="0" y2="8" class="schematic-ground" />
        <line x1="-10" y1="8" x2="10" y2="8" class="schematic-ground" stroke-width="2.5" />
        <line x1="-6" y1="12" x2="6" y2="12" class="schematic-ground" stroke-width="2" />
        <line x1="-2" y1="16" x2="2" y2="16" class="schematic-ground" stroke-width="1.5" />
      </g>
    `;
  } else if (state.bias === "feedback") {
    gateBranch.innerHTML = `
      <!-- Wire from Drain Node (280, 140) up and around through RF to Gate Node (180, 180) -->
      <line x1="280" y1="140" x2="280" y2="115" class="schematic-wire-active" stroke-dasharray="3,3" />
      <line x1="280" y1="115" x2="210" y2="115" class="schematic-wire-active" />
      <!-- Feedback Resistor RF -->
      <rect x="170" y="107" width="40" height="16" rx="2" class="schematic-resistor" />
      <text x="172" y="100" class="schematic-text font-semibold" style="fill: #06b6d4;">RF (Drain-to-Gate)</text>
      <line x1="170" y1="115" x2="130" y2="115" class="schematic-wire-active" />
      <line x1="130" y1="115" x2="130" y2="180" class="schematic-wire-active" />
      <line x1="130" y1="180" x2="180" y2="180" class="schematic-wire-active" />
      <circle cx="180" cy="180" r="3.5" class="schematic-node" />
      <text x="75" y="175" class="schematic-text font-medium" style="fill: #38bdf8;">VG = VD</text>
    `;
  } else if (state.bias === "self") {
    gateBranch.innerHTML = `
      <!-- Gate Resistor RG (1 MΩ) to Ground -->
      <line x1="180" y1="180" x2="140" y2="180" class="schematic-wire" />
      <line x1="140" y1="180" x2="140" y2="215" class="schematic-wire" />
      <rect x="132" y="215" width="16" height="40" rx="2" class="schematic-resistor" />
      <text x="80" y="239" class="schematic-text">RG 1MΩ</text>
      <line x1="140" y1="255" x2="140" y2="290" class="schematic-wire" />
      <g transform="translate(140, 290)">
        <line x1="0" y1="0" x2="0" y2="8" class="schematic-ground" />
        <line x1="-10" y1="8" x2="10" y2="8" class="schematic-ground" stroke-width="2.5" />
        <line x1="-6" y1="12" x2="6" y2="12" class="schematic-ground" stroke-width="2" />
        <line x1="-2" y1="16" x2="2" y2="16" class="schematic-ground" stroke-width="1.5" />
      </g>
    `;
  } else {
    // Fixed bias: DC Source VG
    const vg = state.params.vg !== undefined ? state.params.vg : -1.0;
    gateBranch.innerHTML = `
      <!-- Fixed Gate Voltage Source -->
      <line x1="180" y1="180" x2="140" y2="180" class="schematic-wire" />
      <line x1="140" y1="180" x2="140" y2="215" class="schematic-wire" />
      <!-- DC Cell Symbol -->
      <circle cx="140" cy="235" r="14" fill="#0f172a" stroke="#f59e0b" stroke-width="2" />
      <text x="140" y="239" text-anchor="middle" class="schematic-text font-bold" style="fill: #f59e0b;">VG</text>
      <text x="75" y="239" class="schematic-text">${fmt(vg, 1)}V</text>
      <line x1="140" y1="249" x2="140" y2="285" class="schematic-wire" />
      <g transform="translate(140, 285)">
        <line x1="0" y1="0" x2="0" y2="8" class="schematic-ground" />
        <line x1="-10" y1="8" x2="10" y2="8" class="schematic-ground" stroke-width="2.5" />
        <line x1="-6" y1="12" x2="6" y2="12" class="schematic-ground" stroke-width="2" />
        <line x1="-2" y1="16" x2="2" y2="16" class="schematic-ground" stroke-width="1.5" />
      </g>
    `;
  }
}

// Render Step-by-Step Derivation Equations
function renderDerivations(data) {
  const container = document.getElementById("derivationContainer");
  if (!container) return;

  const equations = data.equations || [];
  if (!equations.length) {
    container.innerHTML = `<div class="text-xs text-slate-500 italic p-2">No derivation steps available.</div>`;
    return;
  }

  let html = "";
  equations.forEach((eq, idx) => {
    let highlightClass = "text-slate-300";
    let badgeHtml = "";

    if (eq.includes("REJECTED")) {
      highlightClass = "text-rose-400 font-semibold";
      badgeHtml = `<span class="px-1.5 py-0.5 rounded text-[10px] bg-rose-500/20 text-rose-300 font-bold ml-1">REJECTED</span>`;
    } else if (eq.includes("PHYSICALLY VALID") || eq.includes("Selected Solution")) {
      highlightClass = "text-emerald-400 font-semibold";
      badgeHtml = `<span class="px-1.5 py-0.5 rounded text-[10px] bg-emerald-500/20 text-emerald-300 font-bold ml-1">ACCEPTED</span>`;
    } else if (eq.includes("Quadratic Form:") || eq.includes("Discriminant:")) {
      highlightClass = "text-amber-300 font-medium";
    } else if (eq.includes("Operating Status Assessment:")) {
      highlightClass = data.valid_model ? "text-cyan-300 font-bold" : "text-amber-400 font-bold";
    }

    html += `
      <div class="derivation-line">
        <span class="derivation-step-num font-mono text-[11px]">${idx + 1}.</span>
        <div class="derivation-text font-mono text-xs ${highlightClass}">
          ${escapeHtml(eq)} ${badgeHtml}
        </div>
      </div>
    `;
  });

  container.innerHTML = html;
}

// Simple HTML escaping helper
function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

// Window load bootstrap
document.addEventListener("DOMContentLoaded", () => {
  initTheme();
  initDeviceButtons();
  initParamInputs();
  updateBiasTopologyOptions();
});
