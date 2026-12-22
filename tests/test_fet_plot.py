"""Tests for the two Lab 06 engineering graphs (Transfer/Bias + Load Line)."""

import unittest

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from src.fet_plot import (
    build_loadline_figure,
    build_transfer_figure,
    loadline_png_bytes,
    transfer_bias_png_bytes,
)
from tests.test_fet_analysis import CASES, run_case

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def find_line(axes, label):
    for line in axes.get_lines():
        if line.get_label() == label:
            return line
    raise AssertionError(f"line with label {label!r} not found")


class TransferFigureTest(unittest.TestCase):
    def test_all_nine_cases_have_curve_bias_line_and_q_marker(self) -> None:
        for case_id, params in CASES.items():
            with self.subTest(case=case_id):
                data = run_case(case_id)
                figure = build_transfer_figure(data)
                try:
                    axes = figure.axes[0]
                    labels = {line.get_label() for line in axes.get_lines()}
                    expected_curve = (
                        "Square-law curve"
                        if data["device"] == "emos"
                        else "Shockley curve"
                    )
                    self.assertIn(expected_curve, labels)
                    self.assertIn("Bias line", labels)
                    self.assertIn("Q-point", labels)
                    self.assertIn("VGS (V)", axes.get_xlabel())
                    self.assertIn("ID (mA)", axes.get_ylabel())

                    qline = find_line(axes, "Q-point")
                    qp = data["qpoint"]
                    self.assertAlmostEqual(qline.get_xdata()[0], qp["vgsq_v"],
                                           places=7)
                    self.assertAlmostEqual(qline.get_ydata()[0], qp["idq_ma"],
                                           places=7)

                    bias = find_line(axes, "Bias line")
                    bx = [float(value) for value in bias.get_xdata()]
                    by = [float(value) for value in bias.get_ydata()]
                    self.assertGreaterEqual(len(bx), 2)
                    self.assertEqual(len(bx), len(by))
                    inputs = data["inputs"]
                    if data["bias"] == "fixed":
                        a_value = inputs["vg_v"]
                        b_value = 0.0
                    elif data["bias"] == "self":
                        a_value = 0.0
                        b_value = inputs["rs_kohm"]
                    elif data["bias"] == "divider":
                        vg = inputs["vdd_v"] * inputs["r2_kohm"] / (
                            inputs["r1_kohm"] + inputs["r2_kohm"]
                        )
                        a_value = vg
                        b_value = inputs["rs_kohm"]
                    else:
                        a_value = inputs["vdd_v"]
                        b_value = inputs["rd_kohm"]
                    for x_value, y_value in zip(bx, by):
                        self.assertAlmostEqual(
                            x_value + b_value * y_value, a_value, places=7
                        )
                finally:
                    plt.close(figure)

    def test_cutoff_marker_sits_on_zero_current_line(self) -> None:
        data = run_case("EE07", vg=1.5)
        figure = build_transfer_figure(data)
        try:
            axes = figure.axes[0]
            qline = find_line(axes, "Q-point")
            self.assertAlmostEqual(qline.get_xdata()[0], 1.5, places=9)
            self.assertAlmostEqual(qline.get_ydata()[0], 0.0, places=9)
            self.assertIn("Cutoff", axes.get_title())
        finally:
            plt.close(figure)

    def test_region_fail_keeps_marker_and_annotation(self) -> None:
        data = run_case("EE02", vdd=6)
        figure = build_transfer_figure(data)
        try:
            axes = figure.axes[0]
            qline = find_line(axes, "Q-point")
            self.assertAlmostEqual(qline.get_xdata()[0], -2.0, places=9)
            self.assertAlmostEqual(qline.get_ydata()[0], 2.0, places=9)
            texts = [text.get_text() for text in axes.texts]
            self.assertTrue(
                any("Region fail" in text for text in texts), texts
            )
        finally:
            plt.close(figure)

    def test_model_limit_has_no_q_marker(self) -> None:
        data = run_case("EE01", vg=1)
        figure = build_transfer_figure(data)
        try:
            axes = figure.axes[0]
            labels = {line.get_label() for line in axes.get_lines()}
            self.assertNotIn("Q-point", labels)
            self.assertIn("Shockley curve", labels)
            self.assertIn("Model limit", axes.get_title())
        finally:
            plt.close(figure)


class LoadlineFigureTest(unittest.TestCase):
    def test_all_nine_cases_have_drain_load_line_and_q_marker(self) -> None:
        for case_id in CASES:
            with self.subTest(case=case_id):
                data = run_case(case_id)
                figure = build_loadline_figure(data)
                try:
                    axes = figure.axes[0]
                    labels = {line.get_label() for line in axes.get_lines()}
                    self.assertIn("Drain load line", labels)
                    self.assertIn("Q-point", labels)
                    self.assertIn("VDS (V)", axes.get_xlabel())
                    self.assertIn("ID (mA)", axes.get_ylabel())

                    inputs = data["inputs"]
                    vdd = inputs["vdd_v"]
                    total_r = inputs["rd_kohm"] + inputs["rs_kohm"]
                    load = find_line(axes, "Drain load line")
                    lx = [float(value) for value in load.get_xdata()]
                    ly = [float(value) for value in load.get_ydata()]
                    self.assertAlmostEqual(min(lx), 0.0, places=7)
                    self.assertAlmostEqual(max(lx), vdd, places=7)
                    for x_value, y_value in zip(lx, ly):
                        self.assertAlmostEqual(
                            y_value, (vdd - x_value) / total_r, places=7
                        )
                    self.assertAlmostEqual(ly[0], vdd / total_r, places=7)
                    self.assertAlmostEqual(ly[-1], 0.0, places=7)

                    qp = data["qpoint"]
                    qline = find_line(axes, "Q-point")
                    self.assertAlmostEqual(qline.get_xdata()[0], qp["vdsq_v"],
                                           places=7)
                    self.assertAlmostEqual(qline.get_ydata()[0], qp["idq_ma"],
                                           places=7)
                finally:
                    plt.close(figure)

    def test_region_fail_loadline_has_warning_annotation(self) -> None:
        data = run_case("EE02", vdd=6)
        figure = build_loadline_figure(data)
        try:
            axes = figure.axes[0]
            qline = find_line(axes, "Q-point")
            self.assertAlmostEqual(qline.get_xdata()[0], 0.0, places=9)
            self.assertAlmostEqual(qline.get_ydata()[0], 2.0, places=9)
            texts = [text.get_text() for text in axes.texts]
            self.assertTrue(any("Region fail" in text for text in texts), texts)
        finally:
            plt.close(figure)

    def test_model_limit_has_no_q_marker(self) -> None:
        data = run_case("EE01", vg=1)
        figure = build_loadline_figure(data)
        try:
            axes = figure.axes[0]
            labels = {line.get_label() for line in axes.get_lines()}
            self.assertNotIn("Q-point", labels)
            self.assertIn("Drain load line", labels)
        finally:
            plt.close(figure)


class PngBytesTest(unittest.TestCase):
    def test_png_wrappers_return_png_for_all_statuses(self) -> None:
        samples = [
            run_case("EE02"),
            run_case("EE07", vg=1.5),
            run_case("EE02", vdd=6),
            run_case("EE01", vg=1),
        ]
        for data in samples:
            with self.subTest(status=data["qpoint"]["status"]):
                transfer = transfer_bias_png_bytes(data)
                loadline = loadline_png_bytes(data)
                self.assertTrue(transfer.startswith(PNG_SIGNATURE))
                self.assertTrue(loadline.startswith(PNG_SIGNATURE))
                self.assertGreater(len(transfer), 1000)
                self.assertGreater(len(loadline), 1000)


if __name__ == "__main__":
    unittest.main()
