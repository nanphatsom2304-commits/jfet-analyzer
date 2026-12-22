"""Tests for server-side SVG schematics of the nine Lab 06 circuits."""

import copy
import unittest

from src.schematic import build_schematic_svg
from tests.test_fet_analysis import CASES, run_case


class SchematicCoverageTest(unittest.TestCase):
    def test_all_nine_cases_render_current_circuit(self) -> None:
        for case_id in CASES:
            with self.subTest(case=case_id):
                data = run_case(case_id)
                svg = build_schematic_svg(data)
                self.assertIn('<svg xmlns="http://www.w3.org/2000/svg"', svg)
                self.assertIn(f'data-device="{data["device"]}"', svg)
                self.assertIn(f'data-bias="{data["bias"]}"', svg)
                self.assertIn(f'data-case="{case_id}"', svg)
                self.assertIn(f'id="symbol-{data["device"]}"', svg)
                self.assertIn(f'data-symbol="{data["device"]}"', svg)
                inputs = data["inputs"]
                self.assertIn(
                    f'VDD = {inputs["vdd_v"]:.3f} V', svg
                )
                self.assertIn(
                    f'RD = {inputs["rd_kohm"]:.3f} kΩ', svg
                )
                self.assertIn(data["case_ref"], svg)
                self.assertIn(data["bias_label"], svg)

    def test_symbols_are_distinct_for_jfet_dmos_and_emos(self) -> None:
        jfet = build_schematic_svg(run_case("EE02"))
        dmos = build_schematic_svg(run_case("EE05"))
        emos = build_schematic_svg(run_case("EE07"))

        self.assertIn('data-channel="junction"', jfet)
        self.assertIn('data-gate="junction"', jfet)
        self.assertNotIn("symbol-dmos", jfet)
        self.assertNotIn("symbol-emos", jfet)

        self.assertIn('data-channel="solid"', dmos)
        self.assertIn('data-gate="insulated"', dmos)
        self.assertNotIn("symbol-jfet", dmos)
        self.assertNotIn("symbol-emos", dmos)

        self.assertIn('data-channel="broken"', emos)
        self.assertIn('data-gate="insulated"', emos)
        self.assertNotIn("symbol-jfet", emos)
        self.assertNotIn("symbol-dmos", emos)


class SchematicWiringTest(unittest.TestCase):
    def test_fixed_bias_has_gate_source_rd_and_no_source_resistor(self) -> None:
        for case_id in ("EE01", "EE04", "EE07"):
            with self.subTest(case=case_id):
                data = run_case(case_id)
                svg = build_schematic_svg(data)
                self.assertIn("VG =", svg)
                self.assertIn("Source grounded", svg)
                self.assertNotIn("RS =", svg)
                self.assertNotIn("R1 =", svg)
                self.assertNotIn("R2 =", svg)
                self.assertNotIn("RG =", svg)

    def test_self_bias_has_rg_and_rs_but_no_divider(self) -> None:
        for case_id in ("EE02", "EE05"):
            with self.subTest(case=case_id):
                data = run_case(case_id)
                svg = build_schematic_svg(data)
                inputs = data["inputs"]
                self.assertIn(
                    f'RG = {inputs["rg_kohm"]:.3f} kΩ', svg
                )
                self.assertIn(
                    f'RS = {inputs["rs_kohm"]:.3f} kΩ', svg
                )
                self.assertNotIn("R1 =", svg)
                self.assertNotIn("R2 =", svg)

    def test_divider_bias_has_r1_r2_and_rs_but_no_rg(self) -> None:
        for case_id in ("EE03", "EE06", "EE08"):
            with self.subTest(case=case_id):
                data = run_case(case_id)
                svg = build_schematic_svg(data)
                inputs = data["inputs"]
                self.assertIn(
                    f'R1 = {inputs["r1_kohm"]:.3f} kΩ', svg
                )
                self.assertIn(
                    f'R2 = {inputs["r2_kohm"]:.3f} kΩ', svg
                )
                self.assertIn(
                    f'RS = {inputs["rs_kohm"]:.3f} kΩ', svg
                )
                self.assertNotIn("RG =", svg)

    def test_feedback_bias_has_rg_from_drain_to_gate_and_grounded_source(self) -> None:
        data = run_case("EE09")
        svg = build_schematic_svg(data)
        inputs = data["inputs"]
        self.assertIn(f'RG = {inputs["rg_kohm"]:.3f} kΩ', svg)
        self.assertIn("VG = VD", svg)
        self.assertIn("Source grounded", svg)
        self.assertNotIn("RS =", svg)
        self.assertNotIn("R1 =", svg)
        self.assertNotIn("R2 =", svg)

    def test_device_parameters_and_node_values_are_shown(self) -> None:
        jfet_svg = build_schematic_svg(run_case("EE02"))
        self.assertIn("IDSS = 8.000 mA", jfet_svg)
        self.assertIn("VP = -4.000 V", jfet_svg)
        self.assertIn("VD = 11.000 V", jfet_svg)
        self.assertIn("VS = 2.000 V", jfet_svg)
        self.assertIn("VG = 0.000 V", jfet_svg)

        emos_svg = build_schematic_svg(run_case("EE09"))
        self.assertIn("VT = 2.000 V", emos_svg)
        self.assertIn("K = 1.000 mA/V²", emos_svg)
        self.assertIn("VD = 4.000 V", emos_svg)

    def test_status_and_warning_are_rendered(self) -> None:
        svg = build_schematic_svg(run_case("EE02", vdd=6))
        self.assertIn("region_fail", svg)
        self.assertIn("Warning", svg)


class SchematicEscapingTest(unittest.TestCase):
    def test_dynamic_labels_are_html_escaped(self) -> None:
        data = copy.deepcopy(run_case("EE02"))
        data["device_label"] = '<script>alert("device")</script>'
        data["bias_label"] = 'A&B "bias"'
        data["case_ref"] = "<EE02>"
        svg = build_schematic_svg(data)
        self.assertNotIn("<script>", svg)
        self.assertNotIn("</script>", svg)
        self.assertIn("&lt;script&gt;", svg)
        self.assertIn("A&amp;B", svg)
        self.assertIn("&lt;EE02&gt;", svg)


if __name__ == "__main__":
    unittest.main()
