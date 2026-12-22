"""DC Q-point analysis for N-channel FET bias circuits (Lab 06).

Interface units follow Lab 05: mA, kOhm and V (K is in mA/V^2). The solver
supports the nine device/bias combinations EE01-EE09:

* JFET: fixed, self, voltage-divider
* d-MOSFET: fixed, self, voltage-divider
* e-MOSFET: fixed, voltage-divider, drain-to-gate feedback

JFET and d-MOSFET use the Shockley equation; e-MOSFET uses the square-law
equation. Every solver filters algebraic roots using the physical bias range
and the device's valid VGS interval, then checks the saturation condition.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

_VOLTAGE_EPS_V = 1e-9
_ROOT_TOL_MA = 1e-12
_RESULT_OVERFLOW_MESSAGE = (
    "ค่าอุปกรณ์ทำให้ผลลัพธ์เกินขอบเขตตัวเลข กรุณาลดค่าลง"
)

DEVICE_LABELS = {
    "jfet": "N-Channel JFET",
    "dmos": "N-Channel d-MOSFET (Depletion)",
    "emos": "N-Channel e-MOSFET (Enhancement)",
}

BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}

SUPPORTED_BIASES = {
    "jfet": ("fixed", "self", "divider"),
    "dmos": ("fixed", "self", "divider"),
    "emos": ("fixed", "divider", "feedback"),
}

ALL_BIASES = ("fixed", "self", "divider", "feedback")

CASE_REFS = {
    ("jfet", "fixed"): "EE01",
    ("jfet", "self"): "EE02",
    ("jfet", "divider"): "EE03",
    ("dmos", "fixed"): "EE04",
    ("dmos", "self"): "EE05",
    ("dmos", "divider"): "EE06",
    ("emos", "fixed"): "EE07",
    ("emos", "divider"): "EE08",
    ("emos", "feedback"): "EE09",
}

_NORMALIZED_KEYS = (
    "device",
    "bias",
    "vdd_v",
    "rd_kohm",
    "rs_kohm",
    "vg_v",
    "r1_kohm",
    "r2_kohm",
    "rg_kohm",
    "idss_ma",
    "vp_v",
    "vt_v",
    "k_ma_per_v2",
)


class InputError(ValueError):
    """Raised when inputs fail validation or the result overflows."""

    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors.values()))


class _OverflowError(Exception):
    """Internal marker for a non-finite intermediate or result."""


def _is_blank(raw: Any) -> bool:
    return raw is None or (isinstance(raw, str) and raw.strip() == "")


def _read_float(
    source: Mapping[str, Any],
    name: str,
    errors: dict[str, str],
    *,
    required: bool,
    default: float | None = None,
) -> float | None:
    raw = source.get(name)
    if _is_blank(raw):
        if required:
            errors[name] = "กรุณากรอกค่านี้"
        return default
    if isinstance(raw, bool):
        errors[name] = "ต้องเป็นตัวเลข"
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        errors[name] = "ต้องเป็นตัวเลข"
        return None
    if not math.isfinite(value):
        errors[name] = "ต้องเป็นตัวเลขที่มีขอบเขตจำกัด"
        return None
    return value


def _require_positive(
    value: float | None,
    name: str,
    errors: dict[str, str],
    message: str,
) -> None:
    if value is not None and name not in errors and value <= 0.0:
        errors[name] = message


def _require_non_negative(
    value: float | None,
    name: str,
    errors: dict[str, str],
    message: str,
) -> None:
    if value is not None and name not in errors and value < 0.0:
        errors[name] = message


def normalize_inputs(
    params: Mapping[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Parse and validate inputs, returning unit-suffixed normalized values."""
    source: Mapping[str, Any] = params or {}
    errors: dict[str, str] = {}
    values: dict[str, Any] = {key: None for key in _NORMALIZED_KEYS}

    raw_device = source.get("device")
    raw_bias = source.get("bias")
    device = "" if raw_device is None else str(raw_device).strip().lower()
    bias = "" if raw_bias is None else str(raw_bias).strip().lower()
    values["device"] = device or None
    values["bias"] = bias or None

    if device not in SUPPORTED_BIASES:
        errors["device"] = (
            "กรุณาเลือกชนิด FET (jfet, dmos หรือ emos)"
            if device == ""
            else "ชนิด FET ต้องเป็น jfet, dmos หรือ emos"
        )
    if bias not in ALL_BIASES:
        errors["bias"] = (
            "กรุณาเลือกวงจรไบอัส"
            if bias == ""
            else "วงจรไบอัสต้องเป็น fixed, self, divider หรือ feedback"
        )
    if not errors and bias not in SUPPORTED_BIASES[device]:
        errors["bias"] = "วงจรไบอัสนี้ไม่รองรับกับชนิด FET ที่เลือก"
    if errors:
        return values, errors

    assert device in SUPPORTED_BIASES and bias in ALL_BIASES

    vdd = _read_float(source, "vdd", errors, required=True)
    values["vdd_v"] = vdd
    _require_positive(vdd, "vdd", errors, "VDD ต้องมากกว่า 0 V")

    rd = _read_float(source, "rd", errors, required=True)
    values["rd_kohm"] = rd
    _require_non_negative(rd, "rd", errors, "RD ต้องไม่ติดลบ (kΩ)")

    if device in ("jfet", "dmos"):
        idss = _read_float(source, "idss", errors, required=True)
        values["idss_ma"] = idss
        _require_positive(idss, "idss", errors, "IDSS ต้องมากกว่า 0 mA")

        vp = _read_float(source, "vp", errors, required=True)
        values["vp_v"] = vp
        if vp is not None and "vp" not in errors and vp >= 0.0:
            errors["vp"] = "VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET"
    else:
        vt = _read_float(source, "vt", errors, required=True)
        values["vt_v"] = vt
        _require_positive(vt, "vt", errors, "VT ต้องมากกว่า 0 V")

        k = _read_float(source, "k", errors, required=True)
        values["k_ma_per_v2"] = k
        _require_positive(k, "k", errors, "K ต้องมากกว่า 0 mA/V²")

    if bias == "fixed":
        rs = _read_float(source, "rs", errors, required=False, default=0.0)
        values["rs_kohm"] = rs
        if rs is not None and "rs" not in errors and abs(rs) > 0.0:
            errors["rs"] = "Fixed Bias ต้องต่อ Source ลงกราวด์ (RS = 0 kΩ)"
        vg = _read_float(source, "vg", errors, required=True)
        values["vg_v"] = vg
    elif bias == "self":
        rs = _read_float(source, "rs", errors, required=True)
        values["rs_kohm"] = rs
        _require_positive(rs, "rs", errors, "Self-Bias ต้องมี RS มากกว่า 0 kΩ")
        rg = _read_float(source, "rg", errors, required=False, default=1000.0)
        values["rg_kohm"] = rg
        _require_positive(rg, "rg", errors, "RG ต้องมากกว่า 0 kΩ")
    elif bias == "divider":
        r1 = _read_float(source, "r1", errors, required=True)
        values["r1_kohm"] = r1
        _require_positive(r1, "r1", errors, "R1 ต้องมากกว่า 0 kΩ")

        r2 = _read_float(source, "r2", errors, required=True)
        values["r2_kohm"] = r2
        _require_positive(r2, "r2", errors, "R2 ต้องมากกว่า 0 kΩ")

        rs = _read_float(source, "rs", errors, required=True)
        values["rs_kohm"] = rs
        _require_non_negative(rs, "rs", errors, "RS ต้องไม่ติดลบ (kΩ)")
    else:  # feedback
        rs = _read_float(source, "rs", errors, required=False, default=0.0)
        values["rs_kohm"] = rs
        if rs is not None and "rs" not in errors and abs(rs) > 0.0:
            errors["rs"] = (
                "Drain-to-Gate Feedback Bias ต้องต่อ Source ลงกราวด์ (RS = 0 kΩ)"
            )
        rg = _read_float(source, "rg", errors, required=False, default=1000.0)
        values["rg_kohm"] = rg
        _require_positive(rg, "rg", errors, "RG ต้องมากกว่า 0 kΩ")

    return values, errors


def _checked(value: float) -> float:
    if not math.isfinite(value):
        raise _OverflowError
    return value


def _gate_bias_voltage(values: dict[str, Any]) -> float:
    bias = values["bias"]
    if bias == "fixed":
        return _checked(values["vg_v"])
    if bias == "self":
        return 0.0
    if bias == "divider":
        r1 = values["r1_kohm"]
        r2 = values["r2_kohm"]
        return _checked(values["vdd_v"] * r2 / (r1 + r2))
    return _checked(values["vdd_v"])  # feedback: VGS = VD = VDD - ID*RD


def _bias_slope(values: dict[str, Any]) -> float:
    bias = values["bias"]
    if bias == "fixed":
        return 0.0
    if bias == "self":
        return _checked(values["rs_kohm"])
    if bias == "divider":
        return _checked(values["rs_kohm"])
    return _checked(values["rd_kohm"])  # feedback


def _model_current(values: dict[str, Any], vgs_v: float) -> float:
    if values["device"] in ("jfet", "dmos"):
        ratio = 1.0 - vgs_v / values["vp_v"]
        return _checked(values["idss_ma"] * ratio * ratio)
    delta = vgs_v - values["vt_v"]
    return _checked(values["k_ma_per_v2"] * delta * delta)


def _quadratic_roots(a: float, b: float, c: float) -> list[float]:
    """Return real roots, using a numerically stable quadratic formula."""
    _checked(a)
    _checked(b)
    _checked(c)
    if abs(a) <= 1e-18:
        if abs(b) <= 1e-18:
            return []
        return [_checked(-c / b)]
    discriminant = _checked(b * b - 4.0 * a * c)
    if discriminant < -1e-12:
        return []
    if discriminant < 0.0:
        discriminant = 0.0
    sqrt_d = math.sqrt(discriminant)
    q = -0.5 * (b + math.copysign(sqrt_d, b))
    if q == 0.0:
        return [0.0]
    roots = [_checked(q / a), _checked(c / q)]
    if abs(roots[0] - roots[1]) <= 1e-12 * max(1.0, abs(roots[0]), abs(roots[1])):
        return [roots[0]]
    return roots


def _empty_node_voltages() -> dict[str, float | None]:
    return {
        "vg_v": None,
        "vs_v": None,
        "vd_v": None,
        "vgs_v": None,
        "vds_v": None,
    }


def _no_qpoint(
    status: str,
    warning: str,
) -> dict[str, Any]:
    return {
        "status": status,
        "qpoint": {
            "idq_ma": None,
            "vgsq_v": None,
            "vdsq_v": None,
            "status": status,
            "model_valid": False,
            "saturation_checked": False,
            "in_saturation": None,
            "saturation_limit_v": None,
            "warnings": [warning],
        },
        "node_voltages": _empty_node_voltages(),
        "saturation_formula": None,
        "limit_v": None,
        "pass_saturation": None,
        "cutoff_threshold_v": None,
    }


def _solve_operating_point(values: dict[str, Any]) -> dict[str, Any]:
    device = values["device"]
    bias = values["bias"]
    vdd = values["vdd_v"]
    rd = values["rd_kohm"]
    rs = values["rs_kohm"]
    is_shockley = device in ("jfet", "dmos")

    if is_shockley:
        threshold = values["vp_v"]
        threshold_name = "VP"
        formula = "VGS - VP"
    else:
        threshold = values["vt_v"]
        threshold_name = "VT"
        formula = "VGS - VT"

    gate_a = _gate_bias_voltage(values)
    slope_b = _bias_slope(values)
    if bias == "divider":
        vg_node = gate_a
    elif bias == "fixed":
        vg_node = values["vg_v"]
    elif bias == "self":
        vg_node = 0.0
    else:
        vg_node = None  # feedback: VG = VD, filled after solving

    # At ID = 0 the bias relation gives VGS = A. If A is at/below cutoff,
    # no positive drain current can flow through this bias network.
    if gate_a <= threshold:
        vgs = gate_a
        vds = vdd
        vg = vdd if bias == "feedback" else vg_node
        assert vg is not None
        warning = (
            f"Cutoff: VGS = {vgs:.3f} V ≤ {threshold_name} = "
            f"{threshold:.3f} V → ID = 0 mA (ไม่นำกระแส)"
        )
        return {
            "status": "cutoff",
            "qpoint": {
                "idq_ma": 0.0,
                "vgsq_v": vgs,
                "vdsq_v": vds,
                "status": "cutoff",
                "model_valid": False,
                "saturation_checked": False,
                "in_saturation": None,
                "saturation_limit_v": None,
                "warnings": [warning],
            },
            "node_voltages": {
                "vg_v": vg,
                "vs_v": 0.0,
                "vd_v": vdd,
                "vgs_v": vgs,
                "vds_v": vds,
            },
            "saturation_formula": formula,
            "limit_v": None,
            "pass_saturation": None,
            "cutoff_threshold_v": threshold,
        }

    # Constant-VGS cases (fixed bias, or a divider/feedback with zero R).
    if abs(slope_b) <= 1e-18:
        vgs = gate_a
        if device == "jfet" and vgs > 0.0:
            return _no_qpoint(
                "model_limit",
                "VGS > 0 V: JFET N-channel ใช้แบบจำลอง Shockley ได้เฉพาะ "
                "VP < VGS <= 0 เท่านั้น — ไม่รายงาน Q-point",
            )
        id_ma = _model_current(values, vgs)
        return _build_conducting_result(
            values,
            id_ma=id_ma,
            vgs=vgs,
            vg_node=vg_node,
            formula=formula,
            threshold=threshold,
            is_shockley=is_shockley,
        )

    # Substitute VGS = A - B*ID into the device equation.
    if is_shockley:
        vp = values["vp_v"]
        idss = values["idss_ma"]
        u0 = _checked(1.0 - gate_a / vp)
        u1 = _checked(slope_b / vp)
        qa = _checked(idss * u1 * u1)
        qb = _checked(2.0 * idss * u0 * u1 - 1.0)
        qc = _checked(idss * u0 * u0)
    else:
        vt = values["vt_v"]
        k = values["k_ma_per_v2"]
        u0 = _checked(gate_a - vt)
        u1 = _checked(-slope_b)
        qa = _checked(k * u1 * u1)
        qb = _checked(2.0 * k * u0 * u1 - 1.0)
        qc = _checked(k * u0 * u0)

    roots = _quadratic_roots(qa, qb, qc)
    physical: list[tuple[float, float]] = []
    for root in roots:
        if not math.isfinite(root) or root < -_ROOT_TOL_MA:
            continue
        id_ma = 0.0 if root < 0.0 else root
        if id_ma <= 0.0:
            continue
        vgs = _checked(gate_a - slope_b * id_ma)
        if device == "jfet":
            valid = values["vp_v"] < vgs <= 0.0
        elif device == "dmos":
            valid = vgs > values["vp_v"]
        else:
            valid = vgs > values["vt_v"]
        if valid:
            physical.append((id_ma, vgs))

    if physical:
        # For these circuits the physical intersection is unique; sorting
        # by current keeps the depletion-mode branch if rounding produces
        # two near-identical candidates.
        id_ma, vgs = min(physical, key=lambda item: item[0])
        return _build_conducting_result(
            values,
            id_ma=id_ma,
            vgs=vgs,
            vg_node=vg_node,
            formula=formula,
            threshold=threshold,
            is_shockley=is_shockley,
        )

    if device == "jfet":
        has_forward_root = any(
            root >= -_ROOT_TOL_MA and (gate_a - slope_b * root) > 0.0
            for root in roots
            if math.isfinite(root)
        )
        if has_forward_root or gate_a > 0.0:
            return _no_qpoint(
                "model_limit",
                "VGS > 0 V: จุดตัดของ Bias Line อยู่นอกช่วง VGS ≤ 0 V "
                "ของ JFET — ไม่รายงาน Q-point",
            )

    return _no_qpoint(
        "no_solution",
        "ไม่พบรากฟิสิกส์ที่สอดคล้องกับแบบจำลองของ FET และวงจรไบอัสนี้",
    )


def _build_conducting_result(
    values: dict[str, Any],
    *,
    id_ma: float,
    vgs: float,
    vg_node: float | None,
    formula: str,
    threshold: float,
    is_shockley: bool,
) -> dict[str, Any]:
    vdd = values["vdd_v"]
    rd = values["rd_kohm"]
    rs = values["rs_kohm"]
    vds = _checked(vdd - id_ma * (rd + rs))
    vs = _checked(id_ma * rs)
    vd = _checked(vdd - id_ma * rd)
    vg = vd if values["bias"] == "feedback" else vg_node
    assert vg is not None
    vg = _checked(vg)

    if is_shockley:
        limit_v = _checked(vgs - values["vp_v"])
    else:
        limit_v = _checked(vgs - values["vt_v"])
    in_saturation = vds >= limit_v - _VOLTAGE_EPS_V

    warnings: list[str] = []
    if not in_saturation:
        model_name = "Shockley" if is_shockley else "Square-law"
        warnings.append(
            f"VDS < {formula}: ไม่อยู่ใน Saturation — แบบจำลอง {model_name} "
            "ไม่ใช้กับจุดนี้ ตัวเลขนี้ไม่ใช่ Q-point ที่เชื่อถือได้"
        )
    if vds < -_VOLTAGE_EPS_V:
        warnings.append("VDS < 0 V: วงจรจ่ายกระแสที่คำนวณได้ไม่พอ")

    status = "model_valid" if in_saturation else "region_fail"
    return {
        "status": status,
        "qpoint": {
            "idq_ma": id_ma,
            "vgsq_v": vgs,
            "vdsq_v": vds,
            "status": status,
            "model_valid": in_saturation,
            "saturation_checked": True,
            "in_saturation": in_saturation,
            "saturation_limit_v": limit_v,
            "warnings": warnings,
        },
        "node_voltages": {
            "vg_v": vg,
            "vs_v": vs,
            "vd_v": vd,
            "vgs_v": vgs,
            "vds_v": vds,
        },
        "saturation_formula": formula,
        "limit_v": limit_v,
        "pass_saturation": in_saturation,
        "cutoff_threshold_v": threshold,
    }


def _fmt(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def _build_explanation(values: dict[str, Any], solved: dict[str, Any]) -> list[str]:
    device = values["device"]
    bias = values["bias"]
    case_ref = CASE_REFS[(device, bias)]
    steps: list[str] = [
        f"กรณี {case_ref}: {DEVICE_LABELS[device]} — {BIAS_LABELS[bias]}"
    ]

    if device in ("jfet", "dmos"):
        steps.append(
            "Device model (Shockley): ID = IDSS (1 - VGS/VP)^2 = "
            f"{_fmt(values['idss_ma'], 3)} mA × "
            f"(1 - VGS / ({_fmt(values['vp_v'], 3)} V))^2"
        )
    else:
        steps.append(
            "Device model (Square-law): ID = K (VGS - VT)^2 = "
            f"{_fmt(values['k_ma_per_v2'], 3)} mA/V² × "
            f"(VGS - {_fmt(values['vt_v'], 3)} V)^2"
        )

    if bias == "fixed":
        steps.append(
            "Bias relation (Fixed): VGS = VG = "
            f"{_fmt(values['vg_v'], 3)} V (Source grounded, RS = 0 kΩ)"
        )
    elif bias == "self":
        steps.append(
            "Bias relation (Self-Bias): VG = 0 V, VGS = -ID × RS = "
            f"-ID × {_fmt(values['rs_kohm'], 3)} kΩ"
        )
    elif bias == "divider":
        vg = values["vdd_v"] * values["r2_kohm"] / (
            values["r1_kohm"] + values["r2_kohm"]
        )
        steps.append(
            "Bias relation (Voltage Divider): VG = VDD × R2/(R1+R2) = "
            f"{_fmt(values['vdd_v'], 3)} × {_fmt(values['r2_kohm'], 3)} / "
            f"({_fmt(values['r1_kohm'], 3)} + {_fmt(values['r2_kohm'], 3)}) "
            f"= {_fmt(vg, 3)} V; VGS = VG - ID × RS = "
            f"{_fmt(vg, 3)} - ID × {_fmt(values['rs_kohm'], 3)} kΩ"
        )
    else:
        steps.append(
            "Bias relation (Drain Feedback): IG ≈ 0, VGS = VG = VD = "
            f"VDD - ID × RD = {_fmt(values['vdd_v'], 3)} - ID × "
            f"{_fmt(values['rd_kohm'], 3)} kΩ "
            f"(RG = {_fmt(values['rg_kohm'], 3)} kΩ ไม่มีผลต่อ DC อุดมคติ)"
        )

    qp = solved["qpoint"]
    status = qp["status"]
    if status in ("model_valid", "region_fail"):
        steps.append(
            f"แก้สมการได้รากฟิสิกส์: IDQ = {_fmt(qp['idq_ma'])} mA, "
            f"VGSQ = {_fmt(qp['vgsq_v'])} V → VDSQ = VDD - ID(RD+RS) = "
            f"{_fmt(values['vdd_v'])} - {_fmt(qp['idq_ma'])} × "
            f"({_fmt(values['rd_kohm'])} + {_fmt(values['rs_kohm'])}) = "
            f"{_fmt(qp['vdsq_v'])} V"
        )
    elif status == "cutoff":
        if device in ("jfet", "dmos"):
            threshold_name = "VP"
            threshold = values["vp_v"]
        else:
            threshold_name = "VT"
            threshold = values["vt_v"]
        steps.append(
            f"Cutoff: VGS = {_fmt(qp['vgsq_v'])} V ≤ "
            f"{threshold_name} = {_fmt(threshold)} V → IDQ = 0 mA "
            "(ไม่นำกระแส)"
        )
    elif status == "model_limit":
        steps.append(
            "Model limit: ค่าที่ได้อยู่นอกช่วง VGS ที่แบบจำลองครอบคลุม — "
            "ไม่รายงาน Q-point"
        )
    else:
        steps.append(
            "No physical solution: ไม่มีรากที่สอดคล้องกับแบบจำลอง — "
            "ไม่รายงาน Q-point"
        )

    nodes = solved["node_voltages"]
    if nodes["vg_v"] is not None:
        steps.append(
            "Node voltages: VG = "
            f"{_fmt(nodes['vg_v'])} V, VS = ID × RS = {_fmt(nodes['vs_v'])} V, "
            f"VD = VDD - ID × RD = {_fmt(nodes['vd_v'])} V; "
            f"VGS = VG - VS = {_fmt(nodes['vgs_v'])} V, "
            f"VDS = VD - VS = {_fmt(nodes['vds_v'])} V"
        )

    if solved["pass_saturation"] is not None:
        relation = "≥" if solved["pass_saturation"] else "<"
        verdict = "PASS" if solved["pass_saturation"] else "FAIL"
        steps.append(
            f"ตรวจ Saturation: VDS = {_fmt(qp['vdsq_v'])} V, "
            f"{solved['saturation_formula']} = {_fmt(solved['limit_v'])} V → "
            f"{_fmt(qp['vdsq_v'])} V {relation} {_fmt(solved['limit_v'])} V "
            f"→ {verdict}"
        )
        if not solved["pass_saturation"]:
            steps.append(
                "ผลนี้ไม่ใช่ Q-point ที่เชื่อถือได้ เนื่องจาก VDS ไม่พอสำหรับ "
                "Saturation ของแบบจำลอง"
            )
    else:
        for warning in qp["warnings"]:
            steps.append(f"Warning: {warning}")

    return steps


def _check_finite_result(result: dict[str, Any]) -> None:
    qp = result["qpoint"]
    nodes = result["node_voltages"]
    numbers = [
        qp["idq_ma"],
        qp["vgsq_v"],
        qp["vdsq_v"],
        qp["saturation_limit_v"],
        nodes["vg_v"],
        nodes["vs_v"],
        nodes["vd_v"],
        nodes["vgs_v"],
        nodes["vds_v"],
    ]
    for number in numbers:
        if number is not None and not math.isfinite(number):
            raise _OverflowError


def analyze(params: Mapping[str, Any] | None) -> dict[str, Any]:
    """Validate and solve one FET bias circuit.

    Returns a JSON-serializable dictionary matching the contract in
    docs/lab06_design.md. Raises InputError for invalid inputs or overflow.
    """
    values, errors = normalize_inputs(params)
    if errors:
        raise InputError(errors)

    try:
        solved = _solve_operating_point(values)
        result = {
            "device": values["device"],
            "device_label": DEVICE_LABELS[values["device"]],
            "bias": values["bias"],
            "bias_label": BIAS_LABELS[values["bias"]],
            "case_ref": CASE_REFS[(values["device"], values["bias"])],
            "inputs": dict(values),
            "qpoint": solved["qpoint"],
            "node_voltages": solved["node_voltages"],
            "explanation": [],
        }
        _check_finite_result(result)
        result["explanation"] = _build_explanation(values, solved)
    except (_OverflowError, OverflowError, ZeroDivisionError):
        raise InputError({"result": _RESULT_OVERFLOW_MESSAGE}) from None
    return result
