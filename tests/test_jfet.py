import contextlib
import io
import os
import tempfile
import unittest

from src import cli
from src.jfet_model import classify, shockley_current, transfer_curve
from src.plot import plot_transfer
from src.self_bias import solve_self_bias
from src.units import fmt, kohm_to_ohm, ma_to_a


class UnitsTest(unittest.TestCase):
    def test_ma_to_a(self) -> None:
        self.assertAlmostEqual(ma_to_a(8.0), 0.008, places=12)
        self.assertAlmostEqual(ma_to_a(0.0), 0.0, places=12)

    def test_kohm_to_ohm(self) -> None:
        self.assertAlmostEqual(kohm_to_ohm(2.0), 2000.0, places=9)
        self.assertAlmostEqual(kohm_to_ohm(0.0), 0.0, places=9)

    def test_fmt_appends_unit(self) -> None:
        self.assertEqual(fmt(2.0, "mA"), "2.000 mA")
        self.assertEqual(fmt(-2.0, "V"), "-2.000 V")

    def test_fmt_digits(self) -> None:
        self.assertEqual(fmt(1.2192236, "mA", digits=4), "1.2192 mA")


class ShockleyTest(unittest.TestCase):
    def test_j1_vgs_zero_equals_idss(self) -> None:
        self.assertAlmostEqual(shockley_current(0.008, -4.0, 0.0), 0.008, places=12)

    def test_j3_vgs_half_vp(self) -> None:
        self.assertAlmostEqual(shockley_current(0.008, -4.0, -2.0), 0.002, places=12)

    def test_j2_at_vp_is_cutoff(self) -> None:
        self.assertEqual(shockley_current(0.008, -4.0, -4.0), 0.0)

    def test_below_vp_is_cutoff(self) -> None:
        self.assertEqual(shockley_current(0.008, -4.0, -5.0), 0.0)

    def test_just_above_vp_is_positive_not_negative(self) -> None:
        current = shockley_current(0.008, -4.0, -4.0 + 1e-9)
        self.assertGreater(current, 0.0)
        self.assertLess(current, 1e-12)

    def test_vgs_positive_rejected(self) -> None:
        with self.assertRaises(ValueError):
            shockley_current(0.008, -4.0, 0.1)

    def test_vp_zero_rejected(self) -> None:
        with self.assertRaises(ValueError):
            shockley_current(0.008, 0.0, -1.0)

    def test_non_finite_rejected(self) -> None:
        with self.assertRaises(ValueError):
            shockley_current(float("nan"), -4.0, -1.0)

    def test_classify(self) -> None:
        self.assertEqual(classify(-4.0, -4.0), "cutoff")
        self.assertEqual(classify(-5.0, -4.0), "cutoff")
        self.assertEqual(classify(-2.0, -4.0), "saturation_range")
        self.assertEqual(classify(0.0, -4.0), "saturation_range")


class TransferCurveTest(unittest.TestCase):
    def test_endpoints_and_count(self) -> None:
        points = transfer_curve(0.008, -4.0, samples=201)
        self.assertEqual(len(points), 201)
        self.assertAlmostEqual(points[0][0], -4.0, places=12)
        self.assertEqual(points[0][1], 0.0)
        self.assertAlmostEqual(points[-1][0], 0.0, places=12)
        self.assertAlmostEqual(points[-1][1], 0.008, places=12)

    def test_monotonic_increasing(self) -> None:
        currents = [current for _, current in transfer_curve(0.008, -4.0)]
        self.assertEqual(currents, sorted(currents))

    def test_two_samples_allowed(self) -> None:
        self.assertEqual(len(transfer_curve(0.008, -4.0, samples=2)), 2)

    def test_one_sample_rejected(self) -> None:
        with self.assertRaises(ValueError):
            transfer_curve(0.008, -4.0, samples=1)


class SelfBiasTest(unittest.TestCase):
    def test_j4(self) -> None:
        result = solve_self_bias(15.0, 2000.0, 1000.0, 0.008, -4.0)
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.idq_a, 0.002, places=9)
        self.assertAlmostEqual(result.vgsq_v, -2.0, places=9)
        self.assertAlmostEqual(result.vdsq_v, 9.0, places=9)
        self.assertAlmostEqual(result.saturation_limit_v, 2.0, places=9)
        self.assertTrue(result.in_saturation)
        self.assertEqual(result.warnings, [])

    def test_j5_vdd6_not_in_saturation(self) -> None:
        result = solve_self_bias(6.0, 2000.0, 1000.0, 0.008, -4.0)
        self.assertAlmostEqual(result.vdsq_v, 0.0, places=9)
        self.assertFalse(result.in_saturation)
        self.assertEqual(len(result.warnings), 1)

    def test_j4_with_rs2k_is_not_rejected(self) -> None:
        result = solve_self_bias(15.0, 2000.0, 2000.0, 0.008, -4.0)
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.idq_a, 0.0012192236, places=9)
        self.assertAlmostEqual(result.vgsq_v, -2.4384471872, places=9)
        self.assertAlmostEqual(result.vdsq_v, 10.1231056256, places=9)
        self.assertTrue(result.in_saturation)

    def test_vdd4_adds_negative_vds_warning(self) -> None:
        result = solve_self_bias(4.0, 2000.0, 1000.0, 0.008, -4.0)
        self.assertAlmostEqual(result.vdsq_v, -2.0, places=9)
        self.assertFalse(result.in_saturation)
        self.assertEqual(len(result.warnings), 2)

    def test_boundary_saturation_passes(self) -> None:
        result = solve_self_bias(8.0, 2000.0, 1000.0, 0.008, -4.0)
        self.assertAlmostEqual(result.vdsq_v, 2.0, places=9)
        self.assertTrue(result.in_saturation)
        self.assertEqual(result.warnings, [])

    def test_huge_rs_warns_near_cutoff(self) -> None:
        result = solve_self_bias(15.0, 2000.0, 1e9, 0.008, -4.0)
        self.assertTrue(result.converged)
        self.assertLess(result.idq_a, 1e-8)
        self.assertTrue(any("Cutoff" in warning for warning in result.warnings))


class PlotTest(unittest.TestCase):
    def test_writes_png_with_labels(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "curve.png")
            figure = plot_transfer(transfer_curve(0.008, -4.0), path)
            axes = figure.axes[0]
            self.assertEqual(axes.get_xlabel(), "VGS (V)")
            self.assertEqual(axes.get_ylabel(), "ID (mA)")
            self.assertGreater(os.path.getsize(path), 5000)

    def test_qpoint_and_hand_point_add_markers(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "curve.png")
            figure = plot_transfer(
                transfer_curve(0.008, -4.0), path,
                qpoint=(-2.0, 0.002), hand_point=(-1.0, 0.0045),
            )
            self.assertGreaterEqual(len(figure.axes[0].lines), 3)

    def test_two_samples_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            plot_transfer(transfer_curve(0.008, -4.0, samples=2),
                          os.path.join(folder, "curve.png"))

    def test_creates_missing_directory(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "outputs", "transfer_curve.png")
            plot_transfer(transfer_curve(0.008, -4.0), path)
            self.assertTrue(os.path.exists(path))


def run_cli(arguments: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(arguments)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.plot = os.path.join(self.folder.name, "curve.png")

    def tearDown(self) -> None:
        self.folder.cleanup()

    def test_j1_single_point(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vgs", "0", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("8.000 mA", out)

    def test_j2_cutoff_point(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vgs", "-4", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("0.000 mA", out)

    def test_j4_qpoint_table(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "15",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 0)
        for fragment in ("IDQ", "2.000 mA", "VGSQ", "VDSQ", "9.000 V", "PASS"):
            self.assertIn(fragment, out)

    def test_j5_prints_warning_and_exits_zero(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "6",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("FAIL", out)
        self.assertIn("WARNING", out)

    def test_hand_check_match(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vgs", "-2", "--vdd", "15",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("MATCH", out)

    def test_hand_check_differs(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vgs", "-1", "--vdd", "15",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("DIFFERS", out)

    def test_j6_vp_positive_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "8", "--vp", "4", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("VP", err)

    def test_j6_vgs_positive_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "8", "--vp", "-4", "--vgs", "1", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("VGS", err)

    def test_missing_idss_rejected(self) -> None:
        code, _, err = run_cli(["--vp", "-4", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("--idss", err)

    def test_incomplete_self_bias_triple_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "15", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("--rd", err)
        self.assertIn("--rs", err)

    def test_non_numeric_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "abc", "--vp", "-4", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("ต้องเป็นตัวเลข", err)

    def test_non_integer_samples_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "8", "--vp", "-4", "--samples", "abc",
                                "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("จำนวนเต็ม", err)

    def test_overflowing_values_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "1e400",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("ขอบเขต", err)

    def test_overflow_during_unit_conversion_rejected(self) -> None:
        code, out, err = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "15",
                                  "--rd", "2", "--rs", "1e308", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("ขอบเขต", err)
        self.assertEqual(out, "")
        self.assertFalse(os.path.exists(self.plot))

    def test_j5_warning_is_thai(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "6",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("ไม่อยู่ใน Saturation", out)
        self.assertNotIn("not in saturation", out)

    def test_huge_rs_from_cli_warns_near_cutoff(self) -> None:
        code, out, _ = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "15",
                                "--rd", "2", "--rs", "1000000", "--plot", self.plot])
        self.assertEqual(code, 0)
        self.assertIn("Cutoff", out)

    def test_creates_plot_file(self) -> None:
        run_cli(["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1",
                 "--plot", self.plot])
        self.assertGreater(os.path.getsize(self.plot), 5000)
