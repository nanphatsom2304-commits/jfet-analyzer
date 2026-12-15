"""N-channel JFET self-bias solver (DC, gate grounded, IG ~ 0).

The self-bias load line gives VGS = -ID * RS. Substituting into Shockley:
f(ID) = ID - IDSS * (1 + ID * RS / VP) ** 2 and the operating point is the
root of f inside the physical range. All functions take SI units: A, V, Ohm.
"""

import math
from dataclasses import dataclass, field

_TOLERANCE_A = 1e-15
_RESIDUAL_A = 1e-9
_VOLTAGE_EPS_V = 1e-9
_NEAR_CUTOFF_FRACTION = 1e-6


@dataclass
class SelfBiasResult:
    """Q-point of the self-bias circuit. Currents in A, voltages in V."""

    idq_a: float
    vgsq_v: float
    vdsq_v: float
    saturation_limit_v: float
    in_saturation: bool
    converged: bool
    warnings: list[str] = field(default_factory=list)


def _no_operating_point() -> SelfBiasResult:
    return SelfBiasResult(
        idq_a=0.0,
        vgsq_v=0.0,
        vdsq_v=0.0,
        saturation_limit_v=0.0,
        in_saturation=False,
        converged=False,
        warnings=["ไม่พบจุดทำงานในช่วง VP <= VGS <= 0"],
    )


def _bisect(idss_a: float, vp_v: float, rs_ohm: float, hi_a: float) -> float:
    """Return the root of f(ID) on [0, hi]; f is strictly increasing there."""

    def f(current_a: float) -> float:
        return current_a - idss_a * (1.0 + current_a * rs_ohm / vp_v) ** 2

    lo_a = 0.0
    hi = hi_a
    for _ in range(200):
        if hi - lo_a < _TOLERANCE_A:
            break
        mid_a = (lo_a + hi) / 2.0
        if f(mid_a) < 0.0:
            lo_a = mid_a
        else:
            hi = mid_a
    return (lo_a + hi) / 2.0


def solve_self_bias(
    vdd_v: float, rd_ohm: float, rs_ohm: float, idss_a: float, vp_v: float
) -> SelfBiasResult:
    """Solve the self-bias Q-point and check the saturation condition.

    Raises ValueError for non-finite inputs or out-of-contract parameters.
    """
    values = (vdd_v, rd_ohm, rs_ohm, idss_a, vp_v)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("ค่าที่ให้ต้องเป็นตัวเลขที่มีขอบเขตจำกัด")
    if vp_v >= 0.0:
        raise ValueError("VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET")
    if idss_a <= 0.0:
        raise ValueError("IDSS ต้องมากกว่า 0 mA")
    if rs_ohm <= 0.0:
        raise ValueError("RS ต้องมากกว่า 0 kOhm")
    hi_a = min(idss_a, abs(vp_v) / rs_ohm)
    if hi_a <= 0.0:
        return _no_operating_point()

    idq_a = _bisect(idss_a, vp_v, rs_ohm, hi_a)
    vgsq_v = -idq_a * rs_ohm
    converged = (
        0.0 < idq_a <= hi_a
        and abs(idq_a - idss_a * (1.0 + idq_a * rs_ohm / vp_v) ** 2) <= _RESIDUAL_A
        and vp_v <= vgsq_v <= 0.0
    )
    if not converged:
        return _no_operating_point()

    vdsq_v = vdd_v - idq_a * (rd_ohm + rs_ohm)
    limit_v = vgsq_v - vp_v
    in_saturation = vdsq_v >= limit_v - _VOLTAGE_EPS_V

    warnings: list[str] = []
    if not in_saturation:
        warnings.append(
            "VDS < VGS - VP: JFET ไม่อยู่ใน Saturation ดังนั้นแบบจำลอง Shockley "
            "ไม่ใช้กับจุดนี้ ตัวเลขเหล่านี้ไม่ใช่ Q-point ที่เชื่อถือได้"
        )
    if vdsq_v < -_VOLTAGE_EPS_V:
        warnings.append(
            "VDS <= 0 V: วงจรจ่ายกระแสที่คำนวณได้ไม่พอ"
        )
    if idq_a < _NEAR_CUTOFF_FRACTION * idss_a:
        warnings.append("IDQ ใกล้ Cutoff: RS อาจใหญ่เกินไป")

    return SelfBiasResult(
        idq_a=idq_a,
        vgsq_v=vgsq_v,
        vdsq_v=vdsq_v,
        saturation_limit_v=limit_v,
        in_saturation=in_saturation,
        converged=True,
        warnings=warnings,
    )
