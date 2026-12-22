const form = document.getElementById("analyzer-form");
const deviceSelect = document.getElementById("device");
const biasSelect = document.getElementById("bias");
const submitBtn = document.getElementById("submit-btn");
const loadPresetBtn = document.getElementById("load-preset");
const formErrors = document.getElementById("form-errors");
const results = document.getElementById("results");
const placeholder = document.getElementById("results-placeholder");
const badge = document.getElementById("result-badge");
const resultCase = document.getElementById("result-case");
const warnings = document.getElementById("warnings");
const tables = document.getElementById("result-tables");
const explanation = document.getElementById("explanation");
const schematicImage = document.getElementById("schematic");
const transferImage = document.getElementById("transfer-plot");
const loadlineImage = document.getElementById("loadline-plot");
const caseButtons = document.querySelectorAll(".case-btn");

const SUPPORTED_BIASES = {
  jfet: ["fixed", "self", "divider"],
  dmos: ["fixed", "self", "divider"],
  emos: ["fixed", "divider", "feedback"],
};

const CASE_REFS = {
  "jfet:fixed": "EE01",
  "jfet:self": "EE02",
  "jfet:divider": "EE03",
  "dmos:fixed": "EE04",
  "dmos:self": "EE05",
  "dmos:divider": "EE06",
  "emos:fixed": "EE07",
  "emos:divider": "EE08",
  "emos:feedback": "EE09",
};

const PRESETS = {
  EE01: { device: "jfet", bias: "fixed", idss: 8, vp: -4, vdd: 15, rd: 2, vg: -2 },
  EE02: { device: "jfet", bias: "self", idss: 8, vp: -4, vdd: 15, rd: 2, rs: 1, rg: 1000 },
  EE03: { device: "jfet", bias: "divider", idss: 8, vp: -4, vdd: 15, rd: 1, rs: 1, r1: 400, r2: 100 },
  EE04: { device: "dmos", bias: "fixed", idss: 8, vp: -4, vdd: 15, rd: 0.5, vg: 1 },
  EE05: { device: "dmos", bias: "self", idss: 8, vp: -4, vdd: 15, rd: 1, rs: 1, rg: 1000 },
  EE06: { device: "dmos", bias: "divider", idss: 8, vp: -4, vdd: 15, rd: 0.5, rs: 0.2, r1: 400, r2: 100 },
  EE07: { device: "emos", bias: "fixed", vt: 2, k: 1, vdd: 15, rd: 2, vg: 4 },
  EE08: { device: "emos", bias: "divider", vt: 2, k: 0.5, vdd: 15, rd: 2, rs: 0.5, r1: 200, r2: 100 },
  EE09: { device: "emos", bias: "feedback", vt: 2, k: 1, vdd: 12, rd: 2, rg: 1000 },
};

const FIELD_RULES = {
  idss: (device) => device !== "emos",
  vp: (device) => device !== "emos",
  vt: (device) => device === "emos",
  k: (device) => device === "emos",
  vg: (device, bias) => bias === "fixed",
  r1: (device, bias) => bias === "divider",
  r2: (device, bias) => bias === "divider",
  rs: (device, bias) => bias === "self" || bias === "divider",
  rg: (device, bias) => bias === "self" || bias === "feedback",
};

const STATUS_LABELS = {
  model_valid: "Saturation — แบบจำลองใช้ได้ (Model Valid)",
  cutoff: "Cutoff — ไม่นำกระแส",
  region_fail: "Region Fail — ผลยังไม่รับรอง (Warning)",
  model_limit: "Model Limit — นอกขอบเขตแบบจำลอง",
  no_solution: "No Physical Solution — ไม่พบจุดทำงาน",
};

let requestSeq = 0;
let debounceTimer = null;

function currentCaseRef() {
  return CASE_REFS[`${deviceSelect.value}:${biasSelect.value}`] || "EE";
}

function formatNumber(value, digits = 3) {
  if (value === null || value === undefined) {
    return "—";
  }
  return Number(value).toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function volts(value) {
  if (value === null || value === undefined) {
    return "—";
  }
  return `${formatNumber(value, 3)} V`;
}

function milliamps(value) {
  if (value === null || value === undefined) {
    return "—";
  }
  return `${formatNumber(value, 3)} mA`;
}

function amps(value) {
  if (value === null || value === undefined) {
    return "—";
  }
  return `${formatNumber(Number(value) / 1000, 6)} A`;
}

function kohms(value) {
  if (value === null || value === undefined) {
    return "—";
  }
  return `${formatNumber(value, 3)} kΩ`;
}

function updateBiasOptions() {
  const supported = SUPPORTED_BIASES[deviceSelect.value] || [];
  for (const option of biasSelect.options) {
    option.disabled = !supported.includes(option.value);
  }
  if (!supported.includes(biasSelect.value)) {
    biasSelect.value = supported[0];
  }
}

function updateFormVisibility() {
  const device = deviceSelect.value;
  const bias = biasSelect.value;
  for (const [name, rule] of Object.entries(FIELD_RULES)) {
    const wrapper = document.getElementById(`field-${name}`);
    const input = form.elements.namedItem(name);
    if (!wrapper || !input) {
      continue;
    }
    const show = rule(device, bias);
    wrapper.hidden = !show;
    input.disabled = !show;
  }
}

function updatePresetLabel() {
  if (loadPresetBtn) {
    loadPresetBtn.textContent = `โหลดค่าตัวอย่าง ${currentCaseRef()}`;
  }
}

function setBusy(isBusy) {
  submitBtn.disabled = isBusy;
  submitBtn.textContent = isBusy ? "กำลังคำนวณ…" : "คำนวณ / Calculate";
}

function clearFieldErrors() {
  formErrors.hidden = true;
  formErrors.textContent = "";
  document.querySelectorAll(".field-error").forEach((node) => node.remove());
  form.querySelectorAll("input, select").forEach((control) => {
    control.removeAttribute("aria-invalid");
  });
}

function showSummary(message) {
  if (!message) {
    formErrors.hidden = true;
    return;
  }
  formErrors.textContent = message;
  formErrors.hidden = false;
}

function hideResults() {
  results.hidden = true;
  placeholder.hidden = false;
  resultCase.hidden = true;
  resultCase.textContent = "";
  badge.textContent = "";
  badge.className = "badge";
  schematicImage.removeAttribute("src");
  transferImage.removeAttribute("src");
  loadlineImage.removeAttribute("src");
}

function showErrors(errors, message) {
  showSummary(message || "กรุณาตรวจสอบค่าที่ป้อน");
  hideResults();
  Object.entries(errors).forEach(([key, text]) => {
    const input = document.getElementById(key);
    if (!input) {
      return;
    }
    const field = input.closest(".field");
    if (!field) {
      return;
    }
    input.setAttribute("aria-invalid", "true");
    const node = document.createElement("p");
    node.className = "field-error";
    node.textContent = text;
    field.appendChild(node);
  });
}

function buildTable(title, rows) {
  const section = document.createElement("section");
  section.className = "result-block";

  const heading = document.createElement("h3");
  heading.textContent = title;
  section.appendChild(heading);

  const table = document.createElement("table");
  const body = document.createElement("tbody");
  rows.forEach(([label, value]) => {
    const row = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = label;
    const td = document.createElement("td");
    td.textContent = value;
    row.append(th, td);
    body.appendChild(row);
  });
  table.appendChild(body);
  section.appendChild(table);
  return section;
}

function inputRows(data) {
  const inputs = data.inputs;
  const rows = [
    ["Device", data.device_label],
    ["Bias", data.bias_label],
    ["Case", data.case_ref],
    ["VDD", volts(inputs.vdd_v)],
    ["RD", kohms(inputs.rd_kohm)],
  ];
  if (inputs.rs_kohm !== null) {
    rows.push(["RS", kohms(inputs.rs_kohm)]);
  }
  if (inputs.vg_v !== null) {
    rows.push(["VG", volts(inputs.vg_v)]);
  }
  if (inputs.r1_kohm !== null) {
    rows.push(["R1", kohms(inputs.r1_kohm)]);
  }
  if (inputs.r2_kohm !== null) {
    rows.push(["R2", kohms(inputs.r2_kohm)]);
  }
  if (inputs.rg_kohm !== null) {
    rows.push(["RG", kohms(inputs.rg_kohm)]);
  }
  if (inputs.idss_ma !== null) {
    rows.push(["IDSS", milliamps(inputs.idss_ma)]);
  }
  if (inputs.vp_v !== null) {
    rows.push(["VP", volts(inputs.vp_v)]);
  }
  if (inputs.vt_v !== null) {
    rows.push(["VT", volts(inputs.vt_v)]);
  }
  if (inputs.k_ma_per_v2 !== null) {
    rows.push(["K", `${formatNumber(inputs.k_ma_per_v2, 3)} mA/V²`]);
  }
  return rows;
}

function qpointRows(data) {
  const qp = data.qpoint;
  const rows = [
    ["IDQ", qp.idq_ma === null ? "— (ไม่รายงาน Q-point)" : `${milliamps(qp.idq_ma)} (${amps(qp.idq_ma)})`],
    ["VGSQ", volts(qp.vgsq_v)],
    ["VDSQ", volts(qp.vdsq_v)],
    ["Operating Status", STATUS_LABELS[qp.status] || qp.status],
  ];
  if (qp.saturation_checked) {
    const formula = data.device === "emos" ? "VGS - VT" : "VGS - VP";
    const symbol = qp.in_saturation ? "≥" : "<";
    const verdict = qp.in_saturation ? "PASS" : "FAIL";
    rows.push([
      "Saturation check",
      `VDS = ${volts(qp.vdsq_v)} ${symbol} ${formula} = ${volts(qp.saturation_limit_v)} → ${verdict}`,
    ]);
  } else if (qp.status === "cutoff") {
    rows.push(["Saturation check", "Cutoff — ไม่ตรวจ Saturation (ID = 0)"]);
  } else {
    rows.push(["Saturation check", "— (ไม่มี Q-point ที่ตรวจสอบได้)"]);
  }
  return rows;
}

function nodeRows(data) {
  const nodes = data.node_voltages;
  return [
    ["VG", volts(nodes.vg_v)],
    ["VS", volts(nodes.vs_v)],
    ["VD", volts(nodes.vd_v)],
    ["VGS = VG − VS", volts(nodes.vgs_v)],
    ["VDS = VD − VS", volts(nodes.vds_v)],
  ];
}

function render(data) {
  const qp = data.qpoint;
  badge.textContent = STATUS_LABELS[qp.status] || qp.status;
  badge.className = `badge badge-${qp.status}`;
  resultCase.textContent = `${data.case_ref} · ${data.device_label} · ${data.bias_label}`;
  resultCase.hidden = false;

  warnings.textContent = "";
  const warningList = qp.warnings || [];
  warningList.forEach((text) => {
    const item = document.createElement("p");
    item.textContent = text;
    warnings.appendChild(item);
  });
  warnings.hidden = warningList.length === 0;

  tables.textContent = "";
  tables.append(
    buildTable("พารามิเตอร์วงจร (Inputs)", inputRows(data)),
    buildTable("Q-Point (DC Operating Point)", qpointRows(data)),
    buildTable("Node Voltages (เทียบ GND)", nodeRows(data))
  );

  explanation.textContent = "";
  const list = document.createElement("ol");
  (data.explanation || []).forEach((step) => {
    const item = document.createElement("li");
    item.textContent = step;
    list.appendChild(item);
  });
  explanation.appendChild(list);

  schematicImage.src = data.schematic_url;
  schematicImage.alt = `วงจร ${data.device_label} — ${data.bias_label} (${data.case_ref})`;
  transferImage.src = data.plot_urls.transfer;
  loadlineImage.src = data.plot_urls.loadline;

  placeholder.hidden = true;
  results.hidden = false;
}

function scheduleAnalyze() {
  clearTimeout(debounceTimer);
  // Invalidate any in-flight response from the previous input state.
  requestSeq += 1;
  debounceTimer = setTimeout(() => {
    runAnalyze();
  }, 300);
}

async function runAnalyze() {
  clearFieldErrors();
  const seq = ++requestSeq;
  setBusy(true);
  const payload = Object.fromEntries(new FormData(form).entries());
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (seq !== requestSeq) {
      return;
    }
    if (!response.ok || !body.ok) {
      showErrors(body.errors || {}, body.message);
      return;
    }
    render(body.data);
  } catch (error) {
    if (seq === requestSeq) {
      showSummary("เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ กรุณาตรวจสอบว่า Flask ยังทำงานอยู่");
      hideResults();
    }
  } finally {
    if (seq === requestSeq) {
      setBusy(false);
    }
  }
}

function setActiveCase(caseRef) {
  caseButtons.forEach((button) => {
    const active = button.dataset.case === caseRef;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", active ? "true" : "false");
  });
}

function applyCase(caseRef) {
  const preset = PRESETS[caseRef];
  if (!preset) {
    return;
  }
  deviceSelect.value = preset.device;
  updateBiasOptions();
  biasSelect.value = preset.bias;
  Object.entries(preset).forEach(([name, value]) => {
    if (name === "device" || name === "bias") {
      return;
    }
    const input = form.elements.namedItem(name);
    if (input) {
      input.value = value;
    }
  });
  updateFormVisibility();
  updatePresetLabel();
  setActiveCase(caseRef);
  clearTimeout(debounceTimer);
  requestSeq += 1;
  runAnalyze();
}

function loadPreset() {
  applyCase(currentCaseRef());
}

function initializeForm() {
  updateBiasOptions();
  updateFormVisibility();
  updatePresetLabel();
  setActiveCase(currentCaseRef());
  runAnalyze();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  clearTimeout(debounceTimer);
  requestSeq += 1;
  runAnalyze();
});

form.addEventListener("change", (event) => {
  setActiveCase(null);
  if (event.target.id === "device" || event.target.id === "bias") {
    updateBiasOptions();
    updateFormVisibility();
    updatePresetLabel();
  }
  scheduleAnalyze();
});

form.addEventListener("input", (event) => {
  setActiveCase(null);
  if (event.target.id !== "device" && event.target.id !== "bias") {
    scheduleAnalyze();
  }
});

if (loadPresetBtn) {
  loadPresetBtn.addEventListener("click", loadPreset);
}

caseButtons.forEach((button) => {
  button.addEventListener("click", () => applyCase(button.dataset.case));
});

initializeForm();
