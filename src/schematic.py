"""Server-side SVG schematics for the nine Lab 06 FET bias circuits.

The diagrams use distinct symbols for JFET (junction gate, arrow touching the
channel), d-MOSFET (insulated gate, solid channel) and e-MOSFET (insulated
gate, broken channel). Component symbols and labels follow the selected bias
network so the drawing matches the equations used by the solver.
"""

from __future__ import annotations

import html
from typing import Any

INK = "#17344b"
MUTED = "#546d83"
ACCENT = "#1d638b"
WARN = "#b85c2c"
LINE = "#b9cbdb"


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _fmt(value: float | None, unit: str) -> str:
    if value is None:
        return "—"
    return f"{value:.3f} {unit}"


def _line(x1: float, y1: float, x2: float, y2: float, cls: str = "wire") -> str:
    return (
        f'<line class="{cls}" x1="{x1:.1f}" y1="{y1:.1f}" '
        f'x2="{x2:.1f}" y2="{y2:.1f}"/>'
    )


def _dot(x: float, y: float) -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{INK}"/>'


def _text(
    x: float,
    y: float,
    content: str,
    *,
    anchor: str = "start",
    size: int = 12,
    fill: str = INK,
    weight: str = "normal",
    cls: str = "label",
) -> str:
    return (
        f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" '
        f'text-anchor="{anchor}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}">{_esc(content)}</text>'
    )


def _resistor_v(
    x: float,
    y_top: float,
    y_bottom: float,
    name: str,
    value_text: str,
    *,
    side: str = "right",
) -> list[str]:
    height = y_bottom - y_top
    points = [(x, y_top)]
    for index in range(6):
        y = y_top + height * (index + 0.5) / 6.0
        dx = 8.0 if index % 2 == 0 else -8.0
        points.append((x + dx, y))
    points.append((x, y_bottom))
    path = " ".join(
        ("M" if index == 0 else "L") + f" {px:.1f} {py:.1f}"
        for index, (px, py) in enumerate(points)
    )
    elements = [
        f'<path class="resistor" d="{path}" fill="none"/>',
    ]
    label_x = x + 18.0 if side == "right" else x - 18.0
    label_anchor = "start" if side == "right" else "end"
    elements.append(
        _text(
            label_x,
            (y_top + y_bottom) / 2.0 + 4.0,
            f"{name} = {value_text}",
            anchor=label_anchor,
            size=11,
            fill=ACCENT,
            weight="bold",
        )
    )
    return elements


def _ground(x: float, y: float) -> list[str]:
    return [
        _line(x - 18, y, x + 18, y, "ground"),
        _line(x - 12, y + 5, x + 12, y + 5, "ground"),
        _line(x - 6, y + 10, x + 6, y + 10, "ground"),
        _text(x, y + 25, "GND", anchor="middle", size=9, fill=MUTED),
    ]


def _fet_symbol(device: str) -> str:
    if device == "jfet":
        return """
  <g id="symbol-jfet" data-symbol="jfet" data-channel="junction" data-gate="junction">
    <line class="symbol" x1="360" y1="145" x2="360" y2="170"/>
    <line class="symbol channel" x1="360" y1="170" x2="360" y2="270"/>
    <line class="symbol" x1="360" y1="270" x2="360" y2="295"/>
    <line class="symbol" x1="300" y1="220" x2="354" y2="220"/>
    <polygon points="360,220 348,214 348,226" fill="#17344b"/>
  </g>"""
    if device == "dmos":
        return """
  <g id="symbol-dmos" data-symbol="dmos" data-channel="solid" data-gate="insulated">
    <line class="symbol" x1="360" y1="145" x2="360" y2="170"/>
    <line class="symbol channel" x1="360" y1="170" x2="360" y2="270"/>
    <line class="symbol" x1="360" y1="270" x2="360" y2="295"/>
    <line class="symbol" x1="300" y1="220" x2="336" y2="220"/>
    <line class="symbol gate-plate" x1="336" y1="176" x2="336" y2="264"/>
    <line class="symbol body" x1="398" y1="220" x2="368" y2="220"/>
    <polygon points="360,220 372,214 372,226" fill="#17344b"/>
    <line class="symbol body" x1="398" y1="220" x2="398" y2="295"/>
    <line class="symbol body" x1="398" y1="295" x2="360" y2="295"/>
  </g>"""
    return """
  <g id="symbol-emos" data-symbol="emos" data-channel="broken" data-gate="insulated">
    <line class="symbol" x1="360" y1="145" x2="360" y2="168"/>
    <line class="symbol channel" x1="360" y1="168" x2="360" y2="190"/>
    <line class="symbol channel" x1="360" y1="208" x2="360" y2="232"/>
    <line class="symbol channel" x1="360" y1="250" x2="360" y2="272"/>
    <line class="symbol" x1="360" y1="272" x2="360" y2="295"/>
    <line class="symbol" x1="300" y1="220" x2="336" y2="220"/>
    <line class="symbol gate-plate" x1="336" y1="176" x2="336" y2="264"/>
    <line class="symbol body" x1="398" y1="220" x2="368" y2="220"/>
    <polygon points="360,220 372,214 372,226" fill="#17344b"/>
    <line class="symbol body" x1="398" y1="220" x2="398" y2="295"/>
    <line class="symbol body" x1="398" y1="295" x2="360" y2="295"/>
  </g>"""


def _bias_description(bias: str) -> str:
    return {
        "fixed": "VGS = VG (เทียบ GND); RD จาก VDD ไป Drain; Source grounded",
        "self": "VG = 0 ผ่าน RG; VGS = -ID × RS; Source ผ่าน RS ลงกราวด์",
        "divider": (
            "VG = VDD × R2/(R1+R2); VGS = VG - ID × RS; "
            "Source ผ่าน RS ลงกราวด์"
        ),
        "feedback": (
            "IG ≈ 0; VGS = VG = VD = VDD - ID × RD; "
            "RG ต่อจาก Drain ไป Gate; Source grounded"
        ),
    }[bias]


def build_schematic_svg(data: dict[str, Any]) -> str:
    """Return a self-contained SVG schematic for the analyzed circuit."""
    device = str(data["device"])
    bias = str(data["bias"])
    status = str(data["qpoint"]["status"])
    device_label = str(data["device_label"])
    bias_label = str(data["bias_label"])
    case_ref = str(data["case_ref"])
    inputs = data["inputs"]
    nodes = data["node_voltages"]

    vdd = inputs["vdd_v"]
    rd = inputs["rd_kohm"]
    rs = inputs["rs_kohm"]

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="820" height="530" '
        f'viewBox="0 0 820 530" role="img" '
        f'aria-labelledby="schematic-title" '
        f'data-device="{_esc(device)}" data-bias="{_esc(bias)}" '
        f'data-case="{_esc(case_ref)}" data-status="{_esc(status)}">',
        "<style>"
        ".wire{stroke:#17344b;stroke-width:2;fill:none;stroke-linecap:round}"
        ".symbol{stroke:#17344b;stroke-width:2.4;fill:none;"
        "stroke-linecap:round;stroke-linejoin:round}"
        ".channel{stroke-width:3.2}"
        ".gate-plate{stroke-width:3}"
        ".body{stroke-width:2}"
        ".resistor{stroke:#0c8078;stroke-width:2.2;"
        "stroke-linecap:round;stroke-linejoin:round}"
        ".ground{stroke:#17344b;stroke-width:2;stroke-linecap:round}"
        ".label{font-family:Tahoma,'Noto Sans Thai','Leelawadee UI',Arial,sans-serif}"
        "</style>",
        f'<rect x="0" y="0" width="820" height="530" fill="#ffffff"/>',
        f'<title id="schematic-title">{_esc(device_label)} — '
        f'{_esc(bias_label)} ({_esc(case_ref)})</title>',
        f"<desc>{_esc(_bias_description(bias))}. "
        f"อ้างอิงแรงดัน: VDD, VD, VS, VG และ VGS/Terminals เทียบ GND "
        f"(Source grounded สำหรับ Fixed Bias / Feedback Bias).</desc>",
    ]

    # Title and supply rail.
    parts.append(
        _text(
            410,
            26,
            f"{device_label} — {bias_label} ({case_ref})",
            anchor="middle",
            size=17,
            weight="bold",
        )
    )
    parts.append(_line(110, 60, 690, 60, "wire"))
    parts.append(_dot(500, 60))
    parts.append(
        _text(
            112,
            48,
            f"VDD = {_fmt(vdd, 'V')}",
            size=12,
            fill=ACCENT,
            weight="bold",
        )
    )

    # Drain resistor from VDD rail to the drain node.
    parts.append(_line(500, 60, 500, 85, "wire"))
    parts.extend(
        _resistor_v(500, 85, 130, "RD", _fmt(rd, "kΩ"))
    )
    parts.append(_line(360, 145, 360, 130, "wire"))
    parts.append(_line(360, 130, 500, 130, "wire"))
    parts.append(_dot(360, 130))
    if nodes["vd_v"] is not None:
        parts.append(
            _text(
                378,
                122,
                f"VD = {_fmt(nodes['vd_v'], 'V')}",
                size=11,
                fill=ACCENT,
                weight="bold",
            )
        )

    # Device symbol and terminal labels.
    parts.append(_fet_symbol(device))
    parts.append(_text(286, 212, "G", anchor="end", size=10, fill=MUTED))
    parts.append(_text(374, 156, "D", size=10, fill=MUTED))
    parts.append(_text(374, 288, "S", size=10, fill=MUTED))

    # Gate lead to the left-hand bias network.
    parts.append(_line(300, 220, 200, 220, "wire"))
    parts.append(_line(200, 220, 200, 220, "wire"))

    if bias == "fixed":
        vg = inputs["vg_v"]
        parts.append(_line(200, 220, 200, 250, "wire"))
        parts.append(
            f'<circle cx="200" cy="270" r="20" fill="#ffffff" '
            f'stroke="{INK}" stroke-width="2"/>'
        )
        top_sign = "+" if vg >= 0 else "−"
        bottom_sign = "−" if vg >= 0 else "+"
        parts.append(
            _text(200, 267, top_sign, anchor="middle", size=13, fill=INK,
                  weight="bold")
        )
        parts.append(
            _text(200, 284, bottom_sign, anchor="middle", size=13, fill=INK,
                  weight="bold")
        )
        parts.append(
            _text(
                228,
                274,
                f"VG = {_fmt(vg, 'V')}",
                size=11,
                fill=ACCENT,
                weight="bold",
            )
        )
        parts.append(_line(200, 290, 200, 335, "wire"))
        parts.extend(_ground(200, 335))
    elif bias == "self":
        parts.append(_dot(200, 220))
        parts.append(_line(200, 220, 200, 240, "wire"))
        parts.extend(
            _resistor_v(200, 240, 300, "RG", _fmt(inputs["rg_kohm"], "kΩ"))
        )
        parts.append(_line(200, 300, 200, 330, "wire"))
        parts.extend(_ground(200, 330))
    elif bias == "divider":
        parts.append(_line(200, 60, 200, 85, "wire"))
        parts.append(_dot(200, 60))
        parts.extend(
            _resistor_v(200, 85, 150, "R1", _fmt(inputs["r1_kohm"], "kΩ"))
        )
        parts.append(_line(200, 150, 200, 220, "wire"))
        parts.append(_dot(200, 220))
        parts.append(_line(200, 220, 200, 250, "wire"))
        parts.extend(
            _resistor_v(200, 250, 315, "R2", _fmt(inputs["r2_kohm"], "kΩ"))
        )
        parts.append(_line(200, 315, 200, 360, "wire"))
        parts.extend(_ground(200, 360))
    else:  # feedback
        parts.append(_line(360, 130, 200, 130, "wire"))
        parts.append(_line(200, 130, 200, 145, "wire"))
        parts.extend(
            _resistor_v(200, 145, 205, "RG", _fmt(inputs["rg_kohm"], "kΩ"))
        )
        parts.append(_line(200, 205, 200, 220, "wire"))
        parts.append(_dot(200, 220))
        parts.append(
            _text(
                212,
                208,
                "VG = VD",
                size=11,
                fill=ACCENT,
                weight="bold",
            )
        )

    # Source network.
    if bias in ("self", "divider"):
        parts.append(_line(360, 295, 360, 315, "wire"))
        parts.append(_dot(360, 310))
        parts.append(_line(360, 315, 360, 315, "wire"))
        if nodes["vs_v"] is not None:
            parts.append(
                _text(
                    378,
                    309,
                    f"VS = {_fmt(nodes['vs_v'], 'V')}",
                    size=11,
                    fill=ACCENT,
                    weight="bold",
                )
            )
        parts.extend(
            _resistor_v(360, 315, 380, "RS", _fmt(rs, "kΩ"))
        )
        parts.append(_line(360, 380, 360, 410, "wire"))
        parts.extend(_ground(360, 410))
    else:
        parts.append(_line(360, 295, 360, 400, "wire"))
        if nodes["vs_v"] is not None:
            parts.append(
                _text(
                    378,
                    321,
                    f"VS = {_fmt(nodes['vs_v'], 'V')}",
                    size=11,
                    fill=ACCENT,
                    weight="bold",
                )
            )
        parts.append(
            _text(378, 354, "Source grounded", size=11, fill=MUTED)
        )
        parts.extend(_ground(360, 400))

    # Gate-node voltage label (for the feedback case, VG = VD is also shown).
    if bias != "fixed" and nodes["vg_v"] is not None:
        gate_label_y = 244 if bias == "feedback" else 208
        parts.append(
            _text(
                212,
                gate_label_y,
                f"VG = {_fmt(nodes['vg_v'], 'V')}",
                size=11,
                fill=ACCENT,
                weight="bold",
            )
        )

    # Component values and operating status.
    if device in ("jfet", "dmos"):
        params_text = (
            f"IDSS = {_fmt(inputs['idss_ma'], 'mA')} · "
            f"VP = {_fmt(inputs['vp_v'], 'V')}"
        )
    else:
        params_text = (
            f"VT = {_fmt(inputs['vt_v'], 'V')} · "
            f"K = {_fmt(inputs['k_ma_per_v2'], 'mA/V²')}"
        )
    status_text = f"Status: {status}"
    warnings = data["qpoint"].get("warnings") or []
    if warnings:
        status_text += " — Warning"
    parts.append(
        _text(
            24,
            452,
            status_text,
            size=11,
            fill=WARN if status != "model_valid" else ACCENT,
            weight="bold",
        )
    )
    parts.append(
        _text(
            24,
            476,
            f"Device: {device_label} · {params_text}",
            size=11,
            fill=INK,
        )
    )
    if warnings:
        warning_text = str(warnings[0])
        if len(warning_text) > 112:
            warning_text = warning_text[:109] + "..."
        parts.append(
            _text(24, 500, f"Warning: {warning_text}", size=10, fill=WARN)
        )

    parts.append("</svg>")
    return "\n".join(parts)
