"""Flask web interface for the JFET analyzer.

Optional presentation layer on top of the CLI modules (src/): it validates
the same mA / kOhm / V inputs, returns a JSON result and renders the
transfer curve with the shared matplotlib plot code.
"""

import math
import urllib.parse

from flask import Flask, Response, jsonify, render_template, request

from src.fet_analysis import InputError, analyze
from src.fet_plot import loadline_png_bytes, transfer_bias_png_bytes
from src.jfet_model import classify, shockley_current, transfer_curve
from src.plot import transfer_png_bytes
from src.schematic import build_schematic_svg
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


# --- Lab 06: FET Bias & Q-Point Analyzer API -------------------------------

_ANALYSIS_QUERY_FIELDS = (
    ("vdd_v", "vdd"),
    ("rd_kohm", "rd"),
    ("rs_kohm", "rs"),
    ("vg_v", "vg"),
    ("r1_kohm", "r1"),
    ("r2_kohm", "r2"),
    ("rg_kohm", "rg"),
    ("idss_ma", "idss"),
    ("vp_v", "vp"),
    ("vt_v", "vt"),
    ("k_ma_per_v2", "k"),
)


def _analysis_query(inputs: dict) -> str:
    params: list[tuple[str, str]] = [
        ("device", str(inputs["device"])),
        ("bias", str(inputs["bias"])),
    ]
    for key, name in _ANALYSIS_QUERY_FIELDS:
        value = inputs.get(key)
        if value is not None:
            params.append((name, str(value)))
    return urllib.parse.urlencode(params)


def _analysis_asset_urls(inputs: dict) -> dict:
    query = _analysis_query(inputs)
    return {
        "transfer": f"/plot_transfer.png?{query}",
        "loadline": f"/plot_loadline.png?{query}",
        "schematic": f"/schematic.svg?{query}",
    }


def _analysis_error_response(errors: dict[str, str]) -> tuple[Response, int]:
    message = errors["result"] if "result" in errors else "กรุณาตรวจสอบค่าที่ป้อน"
    return _error_response(errors, message)


def _analysis_request_payload() -> dict:
    if request.is_json:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise InputError({"request": "JSON body ต้องเป็น object"})
        return payload
    return request.form.to_dict(flat=True)


def _analysis_plain_error(exc: InputError) -> Response:
    message = next(iter(exc.errors.values()), "กรุณาตรวจสอบค่าที่ป้อน")
    return Response(message, status=400, mimetype="text/plain")


@app.post("/api/analyze")
def api_analyze():
    try:
        payload = _analysis_request_payload()
        data = analyze(payload)
    except InputError as exc:
        return _analysis_error_response(exc.errors)
    data = dict(data)
    urls = _analysis_asset_urls(data["inputs"])
    data["plot_urls"] = {
        "transfer": urls["transfer"],
        "loadline": urls["loadline"],
    }
    data["schematic_url"] = urls["schematic"]
    return jsonify({"ok": True, "data": data})


@app.get("/plot_transfer.png")
def plot_transfer_png():
    try:
        data = analyze(request.args)
    except InputError as exc:
        return _analysis_plain_error(exc)
    return Response(transfer_bias_png_bytes(data), mimetype="image/png")


@app.get("/plot_loadline.png")
def plot_loadline_png():
    try:
        data = analyze(request.args)
    except InputError as exc:
        return _analysis_plain_error(exc)
    return Response(loadline_png_bytes(data), mimetype="image/png")


@app.get("/schematic.svg")
def schematic_svg():
    try:
        data = analyze(request.args)
    except InputError as exc:
        return _analysis_plain_error(exc)
    return Response(build_schematic_svg(data), mimetype="image/svg+xml")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
