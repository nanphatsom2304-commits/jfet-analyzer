"""Flask web interface for the JFET analyzer.

Optional presentation layer on top of the CLI modules (src/): it validates
the same mA / kOhm / V inputs, returns a JSON result and renders the
transfer curve with the shared matplotlib plot code.
"""

import math
import urllib.parse

from flask import Flask, Response, jsonify, render_template, request

from src.jfet_model import classify, shockley_current, transfer_curve
from src.plot import transfer_png_bytes
from src.self_bias import solve_self_bias
from src.units import kohm_to_ohm, ma_to_a

app = Flask(__name__)

_FIELDS = ("idss", "vp", "vgs", "vdd", "rd", "rs")
_REQUIRED = ("idss", "vp", "vdd", "rd", "rs")
_SAMPLES = 201


class _Overflow(Exception):
    """Raised when a finite input overflows after unit conversion or maths."""


def _parse_inputs(source) -> tuple[dict[str, float | None], dict[str, str]]:
    values: dict[str, float | None] = {}
    errors: dict[str, str] = {}
    for name in _FIELDS:
        raw = source.get(name)
        text = "" if raw is None else str(raw).strip()
        if text == "":
            if name in _REQUIRED:
                errors[name] = "กรุณากรอกค่านี้"
            else:
                values[name] = None
            continue
        try:
            number = float(text)
        except ValueError:
            errors[name] = "ต้องเป็นตัวเลข"
            continue
        if not math.isfinite(number):
            errors[name] = "ต้องเป็นตัวเลขที่มีขอบเขตจำกัด"
            continue
        values[name] = number
    return values, errors


def _validate(values: dict[str, float | None], errors: dict[str, str]) -> None:
    if "idss" not in errors and values["idss"] is not None and values["idss"] <= 0:
        errors["idss"] = "IDSS ต้องมากกว่า 0 mA"
    if "vp" not in errors and values["vp"] is not None and values["vp"] >= 0:
        errors["vp"] = "VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET"
    if "vgs" not in errors and values["vgs"] is not None and values["vgs"] > 0:
        errors["vgs"] = "VGS ต้องอยู่ในช่วง VP <= VGS <= 0"
    if "vdd" not in errors and values["vdd"] is not None and values["vdd"] <= 0:
        errors["vdd"] = "VDD ต้องมากกว่า 0 V"
    if "rd" not in errors and values["rd"] is not None and values["rd"] < 0:
        errors["rd"] = "RD ต้องไม่ติดลบ (kΩ)"
    if "rs" not in errors and values["rs"] is not None and values["rs"] <= 0:
        errors["rs"] = "RS ต้องมากกว่า 0 kΩ"


def _compute(values: dict[str, float | None]) -> dict:
    idss_a = ma_to_a(values["idss"])
    vp_v = values["vp"]
    rd_ohm = kohm_to_ohm(values["rd"])
    rs_ohm = kohm_to_ohm(values["rs"])
    if not all(math.isfinite(value) for value in (idss_a, rd_ohm, rs_ohm)):
        raise _Overflow()

    curve = transfer_curve(idss_a, vp_v, samples=_SAMPLES)

    transfer = None
    hand_point = None
    if values["vgs"] is not None:
        vgs_v = values["vgs"]
        current_a = shockley_current(idss_a, vp_v, vgs_v)
        region = "cutoff" if classify(vgs_v, vp_v) == "cutoff" else "saturation"
        transfer = {
            "vgs_v": vgs_v,
            "id_ma": current_a * 1000.0,
            "region": region,
        }
        hand_point = (vgs_v, current_a)

    result = solve_self_bias(values["vdd"], rd_ohm, rs_ohm, idss_a, vp_v)

    numbers = [value for point in curve for value in point]
    if transfer is not None:
        numbers.append(transfer["id_ma"])
    if result.converged:
        numbers += [result.idq_a, result.vgsq_v, result.vdsq_v,
                    result.saturation_limit_v]
    if not all(math.isfinite(value) for value in numbers):
        raise _Overflow()

    if not result.converged:
        status = "no_operating_point"
    elif result.in_saturation:
        status = "saturation"
    else:
        status = "not_saturation"

    qpoint = {
        "idq_ma": result.idq_a * 1000.0,
        "vgsq_v": result.vgsq_v,
        "vdsq_v": result.vdsq_v,
        "saturation_limit_v": result.saturation_limit_v,
        "in_saturation": result.in_saturation,
        "converged": result.converged,
        "status": status,
    }
    plot_qpoint = (result.vgsq_v, result.idq_a) if result.converged else None
    payload = {
        "inputs": {
            "idss_ma": values["idss"],
            "vp_v": values["vp"],
            "vgs_v": values["vgs"],
            "vdd_v": values["vdd"],
            "rd_kohm": values["rd"],
            "rs_kohm": values["rs"],
        },
        "transfer": transfer,
        "qpoint": qpoint,
        "warnings": list(result.warnings),
        "plot_url": _plot_url(values),
    }
    return {
        "payload": payload,
        "curve": curve,
        "qpoint": plot_qpoint,
        "hand_point": hand_point,
    }


def _plot_url(values: dict[str, float | None]) -> str:
    query: list[tuple[str, float]] = [
        ("idss", values["idss"]),
        ("vp", values["vp"]),
    ]
    if values["vgs"] is not None:
        query.append(("vgs", values["vgs"]))
    query += [
        ("vdd", values["vdd"]),
        ("rd", values["rd"]),
        ("rs", values["rs"]),
    ]
    return "/plot.png?" + urllib.parse.urlencode(query)


def _error_response(
    errors: dict[str, str],
    message: str = "กรุณาตรวจสอบค่าที่ป้อน",
) -> tuple[Response, int]:
    return jsonify({
        "ok": False,
        "errors": errors,
        "message": message,
    }), 400


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/calculate")
def calculate():
    values, errors = _parse_inputs(request.form)
    if not errors:
        _validate(values, errors)
    if errors:
        return _error_response(errors)
    try:
        analysis = _compute(values)
    except _Overflow:
        message = "ค่าอุปกรณ์ทำให้ผลลัพธ์เกินขอบเขตตัวเลข กรุณาลดค่าลง"
        return _error_response({"result": message}, message)
    return jsonify({"ok": True, "data": analysis["payload"]})


@app.get("/plot.png")
def plot_png():
    values, errors = _parse_inputs(request.args)
    if not errors:
        _validate(values, errors)
    if errors:
        first = next(iter(errors.values()))
        return Response(first, status=400, mimetype="text/plain")
    try:
        analysis = _compute(values)
    except _Overflow:
        return Response(
            "ค่าอุปกรณ์ทำให้ผลลัพธ์เกินขอบเขตตัวเลข",
            status=400,
            mimetype="text/plain",
        )
    png = transfer_png_bytes(
        analysis["curve"],
        qpoint=analysis["qpoint"],
        hand_point=analysis["hand_point"],
    )
    return Response(png, mimetype="image/png")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
