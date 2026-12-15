"""Plot the JFET transfer curve to a PNG file (headless, Agg backend)."""

import io
import os

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

CURVE_COLOR = "#1f4e79"
QPOINT_COLOR = "#c00000"
HAND_COLOR = "#2e7d32"


def _build_figure(
    curve: list[tuple[float, float]],
    *,
    qpoint: tuple[float, float] | None = None,
    hand_point: tuple[float, float] | None = None,
    title: str = "N-channel JFET Transfer Characteristic",
) -> Figure:
    """Build the transfer-curve Figure without saving or closing it."""
    figure, axes = plt.subplots(figsize=(7.5, 5.0))
    vgs_values = [vgs for vgs, _ in curve]
    id_ma = [current * 1000.0 for _, current in curve]

    axes.plot(vgs_values, id_ma, color=CURVE_COLOR, linewidth=2.0,
              label="Shockley transfer curve")
    if vgs_values:
        axes.axvspan(min(vgs_values), max(vgs_values),
                     color=CURVE_COLOR, alpha=0.06)
    if qpoint is not None:
        axes.plot([qpoint[0]], [qpoint[1] * 1000.0], "o", color=QPOINT_COLOR,
                  markersize=8, label="Q-point")
    if hand_point is not None:
        axes.plot([hand_point[0]], [hand_point[1] * 1000.0], "x",
                  color=HAND_COLOR, markersize=9, markeredgewidth=2,
                  label="hand check")

    axes.set_xlabel("VGS (V)")
    axes.set_ylabel("ID (mA)")
    axes.set_title(title)
    axes.grid(True, alpha=0.3)
    axes.legend(loc="upper left")
    figure.tight_layout()
    return figure


def plot_transfer(
    curve: list[tuple[float, float]],
    path: str,
    *,
    qpoint: tuple[float, float] | None = None,
    hand_point: tuple[float, float] | None = None,
    title: str = "N-channel JFET Transfer Characteristic",
) -> Figure:
    """Plot ID (mA) vs VGS (V), save a PNG at `path`, and return the Figure.

    `curve` holds (vgs_v, id_a) samples; `qpoint`/`hand_point` are (vgs_v, id_a).
    """
    figure = _build_figure(
        curve, qpoint=qpoint, hand_point=hand_point, title=title
    )
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return figure


def transfer_png_bytes(
    curve: list[tuple[float, float]],
    *,
    qpoint: tuple[float, float] | None = None,
    hand_point: tuple[float, float] | None = None,
    title: str = "N-channel JFET Transfer Characteristic",
) -> bytes:
    """Render the transfer-curve Figure and return PNG bytes."""
    figure = _build_figure(
        curve, qpoint=qpoint, hand_point=hand_point, title=title
    )
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(figure)
    return buffer.getvalue()
