const form = document.getElementById("jfet-form");
const submitBtn = document.getElementById("submit-btn");
const formErrors = document.getElementById("form-errors");
const results = document.getElementById("results");
const placeholder = document.getElementById("results-placeholder");
const badge = document.getElementById("result-badge");
const warnings = document.getElementById("warnings");
const tables = document.getElementById("result-tables");
const plotFigure = document.getElementById("plot-figure");
const plotImage = document.getElementById("transfer-plot");

const STATUS_LABELS = {
  saturation: "Saturation — แบบจำลอง Shockley ใช้ได้",
  not_saturation: "ไม่อยู่ใน Saturation — มี Warning",
  no_operating_point: "ไม่พบจุดทำงาน",
};

const REGION_LABELS = {
  saturation: "Saturation",
  cutoff: "Cutoff",
};

const number = (value, digits) =>
  Number(value).toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });

const volts = (value) => `${number(value, 3)} V`;
const milliamps = (value) => `${number(value, 3)} mA`;
const kohms = (value) => `${number(value, 3)} kΩ`;

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  resetMessages();
  const payload = new FormData(form);
  setBusy(true);

  try {
    const response = await fetch("/calculate", {
      method: "POST",
      body: payload,
    });
    const body = await response.json();

    if (!response.ok || !body.ok) {
      showErrors(body.errors || {}, body.message);
      return;
    }

    render(body.data);
  } catch (error) {
    showSummary("เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ กรุณาตรวจสอบว่า Flask ยังทำงานอยู่");
  } finally {
    setBusy(false);
  }
});

function setBusy(isBusy) {
  submitBtn.disabled = isBusy;
  submitBtn.textContent = isBusy ? "กำลังคำนวณ…" : "คำนวณ / Calculate";
}

function resetMessages() {
  formErrors.hidden = true;
  formErrors.textContent = "";
  document.querySelectorAll(".field-error").forEach((node) => node.remove());
  document.querySelectorAll(".field input, .field select").forEach((control) => {
    control.removeAttribute("aria-invalid");
  });
  results.hidden = true;
  placeholder.hidden = false;
  plotFigure.hidden = true;
  plotImage.removeAttribute("src");
}

function showSummary(message) {
  if (!message) {
    formErrors.hidden = true;
    return;
  }
  formErrors.textContent = message;
  formErrors.hidden = false;
}

function showErrors(errors, message) {
  showSummary(message || "กรุณาตรวจสอบค่าที่ป้อน");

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

function render(data) {
  const inputs = data.inputs;
  const qpoint = data.qpoint;

  badge.textContent = STATUS_LABELS[qpoint.status] || qpoint.status;
  badge.className = `badge badge-${qpoint.status}`;

  warnings.innerHTML = "";
  data.warnings.forEach((text) => {
    const item = document.createElement("p");
    item.textContent = text;
    warnings.appendChild(item);
  });
  warnings.hidden = data.warnings.length === 0;

  tables.innerHTML = "";
  tables.appendChild(buildTable("Inputs", inputRows(inputs)));

  if (data.transfer) {
    tables.appendChild(buildTable("Transfer Point", [
      ["VGS", volts(data.transfer.vgs_v)],
      ["ID", milliamps(data.transfer.id_ma)],
      ["Region", REGION_LABELS[data.transfer.region] || data.transfer.region],
    ]));
  }

  const qpointRows = [];
  if (qpoint.converged) {
    const verdict = qpoint.in_saturation ? "PASS" : "FAIL";
    qpointRows.push(
      ["IDQ", milliamps(qpoint.idq_ma)],
      ["VGSQ", volts(qpoint.vgsq_v)],
      ["VDSQ", volts(qpoint.vdsq_v)],
      ["Saturation check",
        `VDS ≥ VGS − VP → ${volts(qpoint.vdsq_v)} ≥ ` +
        `${volts(qpoint.saturation_limit_v)} ${verdict}`],
    );
  } else {
    qpointRows.push(["สถานะ", "ไม่พบจุดทำงานในช่วง VP ≤ VGS ≤ 0"]);
  }
  tables.appendChild(buildTable("Self-Bias Q-Point", qpointRows));

  plotImage.src = data.plot_url;
  plotFigure.hidden = false;

  placeholder.hidden = true;
  results.hidden = false;
}

function inputRows(inputs) {
  const rows = [
    ["IDSS", milliamps(inputs.idss_ma)],
    ["VP", volts(inputs.vp_v)],
  ];
  if (inputs.vgs_v !== null) {
    rows.push(["VGS", volts(inputs.vgs_v)]);
  }
  rows.push(
    ["VDD", volts(inputs.vdd_v)],
    ["RD", kohms(inputs.rd_kohm)],
    ["RS", kohms(inputs.rs_kohm)],
  );
  return rows;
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
