"""Engineering graphs for Lab 06: Transfer+Bias and DC Drain Load Line."""

from __future__ import annotations

import io
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

CURVE_COLOR = "#1f4e79"
BIAS_COLOR = "#0c8078"
QPOINT_COLOR = "#c00000"
WARN_COLOR = "#b85c2c"


def _linspace(start: float, stop: float, count: int = 100) -> list[float]:
    if count < 2:
        return [start]
    step = (stop - start) / (count - 1)
    return [start + step * index for index in range(count)]


def _device_curve(data: dict[str, Any]) -> tuple[list[float], list[float]]:
    inputs = data["inputs"]
    device = data["device"]
    qpoint = data["qpoint"]
    q_vgs = qpoint["vgsq_v"]

    if device == "emos":
        vt = inputs["vt_v"]
        k = inputs["k_ma_per_v2"]
        x_min = min(0.0, q_vgs) if q_vgs is not None else 0.0
        x_max = max(
            vt + 1.0,
            (q_vgs + 1.0) if q_vgs is not None else 0.0,
        )
        xs = _linspace(x_min, x_max, 201)
        ys = [k * max(vgs - vt, 0.0) ** 2 for vgs in xs]
        return xs, ys

    vp = inputs["vp_v"]
    idss = inputs["idss_ma"]
    x_min = vp
    if device == "dmos":
        x_max = max(
            0.0,
            (q_vgs + 1.0) if q_vgs is not None else 1.0,
        )
    else:
        x_max = 0.0
    xs = _linspace(x_min, x_max, 201)
    ys = []
    for vgs in xs:
        if vgs <= vp:
            ys.append(0.0)
        else:
            ys.append(idss * (1.0 - vgs / vp) ** 2)
    return xs, ys


def _bias_gate_coefficients(data: dict[str, Any]) -> tuple[float, float]:
    inputs = data["inputs"]
    bias = data["bias"]
    if bias == "fixed":
        return inputs["vg_v"], 0.0
    if bias == "self":
        return 0.0, inputs["rs_kohm"]
    if bias == "divider":
        vg = inputs["vdd_v"] * inputs["r2_kohm"] / (
            inputs["r1_kohm"] + inputs["r2_kohm"]
        )
        return vg, inputs["rs_kohm"]
    return inputs["vdd_v"], inputs["rd_kohm"]


def _status_title(status: str) -> str:
    return {
        "model_valid": "Model valid — Saturation",
        "cutoff": "Cutoff",
        "region_fail": "Region fail — Warning",
        "model_limit": "Model limit — No Q-point",
        "no_solution": "No physical solution",
    }.get(status, status)


def _add_region_warning(axes, text: str = "Region fail: VDS < saturation limit") -> None:
    axes.text(
        0.02,
        0.97,
        text,
        transform=axes.transAxes,
        va="top",
        ha="left",
        fontsize=9,
        color="#8a3a12",
        bbox={"facecolor": "#fff0e2", "edgecolor": "#e2b48f", "pad": 4},
    )


def build_transfer_figure(data: dict[str, Any]) -> Figure:
    """Build Transfer Characteristic + Bias Line on VGS (V) vs ID (mA)."""
    xs, ys = _device_curve(data)
    qpoint = data["qpoint"]
    status = qpoint["status"]
    q_vgs = qpoint["vgsq_v"]
    q_id = qpoint["idq_ma"]

    figure, axes = plt.subplots(figsize=(7.5, 5.0))
    curve_label = "Square-law curve" if data["device"] == "emos" else "Shockley curve"
    axes.plot(xs, ys, color=CURVE_COLOR, linewidth=2.0, label=curve_label)

    a_value, b_value = _bias_gate_coefficients(data)
    x_min_plot = min(xs[0], (q_vgs - 0.5) if q_vgs is not None else xs[0])
    x_max_plot = max(xs[-1], (q_vgs + 0.5) if q_vgs is not None else xs[-1])
    if b_value <= 1e-18:
        x_min_plot = min(x_min_plot, a_value - 0.5)
        x_max_plot = max(x_max_plot, a_value + 0.5)
    if x_max_plot - x_min_plot <= 1e-9:
        x_max_plot = x_min_plot + 1.0

    y_max_plot = max(max(ys, default=0.0) * 1.1, 0.5)
    if q_id is not None:
        y_max_plot = max(y_max_plot, q_id * 1.25 + 0.1)

    if b_value <= 1e-18:
        bias_x = [a_value, a_value]
        bias_y = [0.0, y_max_plot]
    else:
        y_low = max(0.0, (a_value - x_max_plot) / b_value)
        y_high = min(y_max_plot, (a_value - x_min_plot) / b_value)
        if y_high < y_low:
            # This only occurs when no positive-current part of the line is
            # visible; keep a short segment around ID = 0.
            y_low = 0.0
            y_high = min(y_max_plot, 0.05)
        bias_y = _linspace(y_low, y_high, 100)
        bias_x = [a_value - b_value * current for current in bias_y]
    axes.plot(bias_x, bias_y, color=BIAS_COLOR, linewidth=2.0,
              linestyle="--", label="Bias line")

    if q_vgs is not None and q_id is not None:
        axes.plot([q_vgs], [q_id], "o", color=QPOINT_COLOR, markersize=8,
                  label="Q-point")
        axes.annotate(
            f"Q ({q_vgs:.2f} V, {q_id:.2f} mA)",
            xy=(q_vgs, q_id),
            xytext=(8, 8),
            textcoords="offset points",
            fontsize=9,
            color=QPOINT_COLOR,
        )

    if status == "region_fail":
        _add_region_warning(axes)

    device_name = "e-MOSFET" if data["device"] == "emos" else (
        "d-MOSFET" if data["device"] == "dmos" else "JFET"
    )
    axes.set_xlim(x_min_plot, x_max_plot)
    axes.set_ylim(0.0, y_max_plot)
    axes.set_xlabel("VGS (V)")
    axes.set_ylabel("ID (mA)")
    axes.set_title(
        f"{device_name} — {data['bias_label']}: Transfer Curve + Bias Line "
        f"({_status_title(status)})"
    )
    axes.grid(True, alpha=0.3)
    axes.legend(loc="best")
    figure.tight_layout()
    return figure


def build_loadline_figure(data: dict[str, Any]) -> Figure:
    """Build DC Drain Load Line on VDS (V) vs ID (mA) with the Q-point."""
    inputs = data["inputs"]
    qpoint = data["qpoint"]
    status = qpoint["status"]
    vdd = inputs["vdd_v"]
    total_r = inputs["rd_kohm"] + inputs["rs_kohm"]

    figure, axes = plt.subplots(figsize=(7.5, 5.0))
    if total_r > 0.0:
        load_x = [0.0, vdd]
        load_y = [vdd / total_r, 0.0]
    else:
        load_x = [vdd, vdd]
        load_y = [0.0, max(1.0, (qpoint["idq_ma"] or 0.0) * 1.25 + 0.1)]
    axes.plot(load_x, load_y, color=BIAS_COLOR, linewidth=2.0,
              linestyle="--", label="Drain load line")

    if qpoint["vdsq_v"] is not None and qpoint["idq_ma"] is not None:
        axes.plot(
            [qpoint["vdsq_v"]],
            [qpoint["idq_ma"]],
            "o",
            color=QPOINT_COLOR,
            markersize=8,
            label="Q-point",
        )
        axes.annotate(
            f"Q ({qpoint['vdsq_v']:.2f} V, {qpoint['idq_ma']:.2f} mA)",
            xy=(qpoint["vdsq_v"], qpoint["idq_ma"]),
            xytext=(8, 8),
            textcoords="offset points",
            fontsize=9,
            color=QPOINT_COLOR,
        )

    if status == "region_fail":
        _add_region_warning(axes)

    device_name = "e-MOSFET" if data["device"] == "emos" else (
        "d-MOSFET" if data["device"] == "dmos" else "JFET"
    )
    axes.set_xlabel("VDS (V)")
    axes.set_ylabel("ID (mA)")
    axes.set_title(f"{device_name} — DC Drain Load Line ({_status_title(status)})")
    axes.grid(True, alpha=0.3)
    axes.legend(loc="best")
    figure.tight_layout()
    return figure


def _figure_png_bytes(figure: Figure) -> bytes:
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(figure)
    return buffer.getvalue()


def transfer_bias_png_bytes(data: dict[str, Any]) -> bytes:
    """Render the Transfer+Bias figure and return PNG bytes."""
    return _figure_png_bytes(build_transfer_figure(data))


def loadline_png_bytes(data: dict[str, Any]) -> bytes:
    """Render the Drain Load Line figure and return PNG bytes."""
    return _figure_png_bytes(build_loadline_figure(data))
