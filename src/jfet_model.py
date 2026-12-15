"""Shockley transfer model for an N-channel JFET (DC, saturation region).

All functions take SI units: A, V. Interface conversion happens in `units`.
"""

import math

CUTOFF = "cutoff"
SATURATION_RANGE = "saturation_range"


def _require_finite(**values: float) -> None:
    for name, value in values.items():
        if not math.isfinite(value):
            raise ValueError(f"{name} ต้องเป็นตัวเลขที่มีขอบเขตจำกัด")


def shockley_current(idss_a: float, vp_v: float, vgs_v: float) -> float:
    """Return the drain current in A for one gate-source voltage.

    Returns 0.0 when VGS <= VP (cutoff). Raises ValueError when VP >= 0,
    IDSS <= 0, VGS > 0, or any input is not finite.
    """
    _require_finite(idss_a=idss_a, vp_v=vp_v, vgs_v=vgs_v)
    if vp_v >= 0.0:
        raise ValueError("VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET")
    if idss_a <= 0.0:
        raise ValueError("IDSS ต้องมากกว่า 0 mA")
    if vgs_v <= vp_v:
        return 0.0
    if vgs_v > 0.0:
        raise ValueError("VGS ต้องอยู่ในช่วง VP <= VGS <= 0")
    return idss_a * (1.0 - vgs_v / vp_v) ** 2


def classify(vgs_v: float, vp_v: float) -> str:
    """Return CUTOFF when VGS <= VP, otherwise SATURATION_RANGE."""
    return CUTOFF if vgs_v <= vp_v else SATURATION_RANGE


def transfer_curve(
    idss_a: float, vp_v: float, samples: int = 201
) -> list[tuple[float, float]]:
    """Return (vgs_v, id_a) samples from VP to 0 V inclusive."""
    if samples < 2:
        raise ValueError("samples ต้องมีอย่างน้อย 2 จุด")
    step_v = (0.0 - vp_v) / (samples - 1)
    points: list[tuple[float, float]] = []
    for index in range(samples):
        if index == samples - 1:
            vgs_v = 0.0
        else:
            vgs_v = vp_v + step_v * index
        points.append((vgs_v, shockley_current(idss_a, vp_v, vgs_v)))
    return points
