"""Command line interface: validate, compute, print, plot.

Interface units are mA / kOhm / V; the physics modules work in SI.
"""

import argparse
import math
import sys

from src.jfet_model import classify, shockley_current, transfer_curve
from src.plot import plot_transfer
from src.self_bias import solve_self_bias
from src.units import fmt, kohm_to_ohm, ma_to_a

DEFAULT_PLOT_PATH = "outputs/transfer_curve.png"
HAND_CHECK_TOLERANCE = 1e-6


def _number(text: str) -> float:
    """argparse type that reports a Thai message for non-numeric input."""
    try:
        return float(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("ต้องเป็นตัวเลข") from error


def _sample_count(text: str) -> int:
    """argparse type that reports a Thai message for a non-integer count."""
    try:
        return int(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("ต้องเป็นจำนวนเต็ม") from error


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jfet-analyzer",
        description=(
            "วิเคราะห์ N-channel JFET: เส้น Transfer ตามแบบจำลอง Shockley "
            "และ Q-point ของวงจร Self-Bias (หน่วย mA, kOhm, V)"
        ),
    )
    parser.add_argument("--idss", type=_number, help="IDSS ในหน่วย mA (บังคับ, > 0)")
    parser.add_argument("--vp", type=_number,
                        help="VP (pinch-off) ในหน่วย V (บังคับ, < 0)")
    parser.add_argument("--vgs", type=_number,
                        help="จุด VGS เดียวในหน่วย V (VP <= VGS <= 0)")
    parser.add_argument("--vdd", type=_number, help="แรงดัน VDD ในหน่วย V (> 0)")
    parser.add_argument("--rd", type=_number, help="RD ในหน่วย kOhm (>= 0)")
    parser.add_argument("--rs", type=_number, help="RS ในหน่วย kOhm (> 0)")
    parser.add_argument("--plot", default=DEFAULT_PLOT_PATH,
                        help=f"path ของไฟล์ PNG (ค่าเริ่มต้น: {DEFAULT_PLOT_PATH})")
    parser.add_argument("--samples", type=_sample_count, default=201,
                        help="จำนวนจุดบนกราฟ (>= 2)")
    return parser


def _validate(args: argparse.Namespace) -> str | None:
    """Return the first contract violation as a message, or None when valid."""
    if args.idss is None:
        return "ขาด --idss (ต้องระบุ IDSS เป็น mA)"
    if args.vp is None:
        return "ขาด --vp (ต้องระบุ VP เป็น V และต้องน้อยกว่า 0)"

    provided = [value for value in (args.idss, args.vp, args.vgs,
                                    args.vdd, args.rd, args.rs)
                if value is not None]
    if not all(math.isfinite(value) for value in provided):
        return "ค่าที่ให้เกินขอบเขตตัวเลข (inf/nan)"

    if args.vp >= 0:
        return (
            "--vp ไม่ถูกต้อง: VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET "
            f"(ได้ {fmt(args.vp, 'V')})"
        )
    if args.idss <= 0:
        return f"--idss ต้องมากกว่า 0 mA (ได้ {fmt(args.idss, 'mA')})"

    triple = (("--vdd", args.vdd), ("--rd", args.rd), ("--rs", args.rs))
    if any(value is not None for _, value in triple):
        missing = [flag for flag, value in triple if value is None]
        if missing:
            return (
                "ถ้าทำ Self-Bias ต้องให้ --vdd, --rd, --rs ครบทั้งสาม "
                f"(ขาด {', '.join(missing)})"
            )

    if args.vdd is not None:
        if args.vdd <= 0:
            return "--vdd ต้องมากกว่า 0 V"
        if args.rd < 0:
            return "--rd ต้องไม่ติดลบ (kOhm)"
        if args.rs <= 0:
            return "--rs ต้องมากกว่า 0 kOhm"

    if args.vgs is not None and args.vgs > 0:
        return "--vgs ต้องอยู่ในช่วง VP <= VGS <= 0"
    if args.samples < 2:
        return "--samples ต้องมีอย่างน้อย 2 จุด"
    return None


def _print_transfer(args: argparse.Namespace, idss_a: float, vp_v: float) -> None:
    print("=== JFET Transfer Characteristic ===")
    print(f"IDSS = {fmt(args.idss, 'mA')}    VP = {fmt(args.vp, 'V')}"
          "    (N-channel JFET, Shockley model)")
    if args.vgs is not None:
        current_a = shockley_current(idss_a, vp_v, args.vgs)
        region = "Cutoff" if classify(args.vgs, vp_v) == "cutoff" else "Saturation"
        print(f"VGS = {fmt(args.vgs, 'V')}  ->  ID = "
              f"{fmt(current_a * 1000.0, 'mA')}  [{region}]")


def _print_self_bias(result, args: argparse.Namespace) -> None:
    print()
    print("=== Self-Bias Q-Point ===")
    print(f"VDD = {fmt(args.vdd, 'V')}    RD = {fmt(args.rd, 'kOhm')}"
          f"    RS = {fmt(args.rs, 'kOhm')}")
    if not result.converged:
        print("สถานะ: ไม่พบจุดทำงาน")
        for warning in result.warnings:
            print(f"WARNING: {warning}")
        return

    print(f"IDQ  = {fmt(result.idq_a * 1000.0, 'mA')}")
    print(f"VGSQ = {fmt(result.vgsq_v, 'V')}")
    print(f"VDSQ = {fmt(result.vdsq_v, 'V')}")
    verdict = "PASS" if result.in_saturation else "FAIL"
    print(f"Check: VDS >= VGS - VP  ->  {fmt(result.vdsq_v, 'V')} >= "
          f"{fmt(result.saturation_limit_v, 'V')}  {verdict}")
    if result.in_saturation:
        print("สถานะ: Saturation - แบบจำลอง Shockley ใช้ได้")
    else:
        print("สถานะ: ไม่อยู่ใน Saturation")
    for warning in result.warnings:
        print(f"WARNING: {warning}")


def _print_hand_check(args: argparse.Namespace, result, idss_a: float,
                      vp_v: float) -> None:
    current_a = shockley_current(idss_a, vp_v, args.vgs)
    print()
    print("=== Hand Check Point ===")
    print(f"VGS = {fmt(args.vgs, 'V')}  ->  ID = {fmt(current_a * 1000.0, 'mA')}")
    if not result.converged:
        return
    delta_ma = (current_a - result.idq_a) * 1000.0
    delta_v = args.vgs - result.vgsq_v
    matched = (abs(delta_ma) <= HAND_CHECK_TOLERANCE
               and abs(delta_v) <= HAND_CHECK_TOLERANCE)
    verdict = "MATCH" if matched else (
        f"DIFFERS by {fmt(delta_ma, 'mA')} (current) / {fmt(delta_v, 'V')} (voltage)"
    )
    print(f"Compared with Q-point (VGSQ = {fmt(result.vgsq_v, 'V')}, "
          f"IDQ = {fmt(result.idq_a * 1000.0, 'mA')})  ->  {verdict}")


def main(argv: list[str] | None = None) -> int:
    """Run the analyzer. Returns 0 on success and 2 on invalid input."""
    try:
        args = _build_parser().parse_args(argv)
    except SystemExit as exit_signal:
        return int(exit_signal.code or 0)

    error = _validate(args)
    if error is not None:
        print(error, file=sys.stderr)
        return 2

    idss_a = ma_to_a(args.idss)
    vp_v = args.vp
    rd_ohm = kohm_to_ohm(args.rd) if args.rd is not None else None
    rs_ohm = kohm_to_ohm(args.rs) if args.rs is not None else None
    converted = [idss_a] + [value for value in (rd_ohm, rs_ohm)
                            if value is not None]
    if not all(math.isfinite(value) for value in converted):
        print("ค่าที่ให้ทำให้ผลลัพธ์เกินขอบเขตตัวเลข", file=sys.stderr)
        return 2

    curve = transfer_curve(idss_a, vp_v, samples=args.samples)
    result = None
    if args.vdd is not None:
        result = solve_self_bias(args.vdd, rd_ohm, rs_ohm, idss_a, vp_v)

    numbers = [value for point in curve for value in point]
    if result is not None and result.converged:
        numbers += [result.idq_a, result.vgsq_v, result.vdsq_v]
    if not all(math.isfinite(value) for value in numbers):
        print("ค่าที่ให้ทำให้ผลลัพธ์เกินขอบเขตตัวเลข", file=sys.stderr)
        return 2

    _print_transfer(args, idss_a, vp_v)
    if result is not None:
        _print_self_bias(result, args)
        if args.vgs is not None:
            _print_hand_check(args, result, idss_a, vp_v)

    qpoint = None
    if result is not None and result.converged:
        qpoint = (result.vgsq_v, result.idq_a)
    hand_point = None
    if args.vgs is not None:
        hand_point = (args.vgs, shockley_current(idss_a, vp_v, args.vgs))

    plot_transfer(curve, args.plot, qpoint=qpoint, hand_point=hand_point)
    print()
    print(f"Plot saved: {args.plot}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
