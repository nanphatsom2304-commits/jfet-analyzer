"""Flask API and page tests for the Lab 06 FET Bias Analyzer."""

import copy
import re
import unittest

from app import app
from tests.test_fet_analysis import CASES

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class Lab6PageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_index_renders_lab06_controls_and_local_assets(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('lang="th"', html)
        self.assertIn('id="analyzer-form"', html)
        for field in (
            "device", "bias", "vdd", "rd", "rs", "vg", "r1", "r2", "rg",
            "idss", "vp", "vt", "k",
        ):
            self.assertIn(f'name="{field}"', html, field)
        for selector in (
            'id="device"', 'id="bias"', 'id="result-badge"',
            'id="warnings"', 'id="result-tables"', 'id="explanation"',
            'id="schematic"', 'id="transfer-plot"', 'id="loadline-plot"',
        ):
            self.assertIn(selector, html, selector)
        for option in (
            'value="jfet"', 'value="dmos"', 'value="emos"',
            'value="fixed"', 'value="self"', 'value="divider"',
            'value="feedback"',
        ):
            self.assertIn(option, html, option)
        self.assertIn("/static/style.css", html)
        self.assertIn("/static/app.js", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)

    def test_index_has_nine_clickable_case_buttons_after_actions(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        self.assertIn('id="case-picker"', html)
        self.assertLess(
            html.index('class="actions"'),
            html.index('id="case-picker"'),
            "case buttons must follow the Calculate/preset actions",
        )
        buttons = {}
        for match in re.finditer(r"<button([^>]*)>(.*?)</button>", html, re.S):
            attrs, inner = match.groups()
            case_match = re.search(r'data-case="(EE\d\d)"', attrs)
            if not case_match:
                continue
            case_id = case_match.group(1)
            self.assertIn('type="button"', attrs, case_id)
            self.assertIn('class="case-btn"', attrs, case_id)
            self.assertIn('aria-pressed="false"', attrs, case_id)
            label = " ".join(re.sub(r"<[^>]+>", " ", inner).split())
            buttons[case_id] = label

        expected_order = [f"EE0{i}" for i in range(1, 10)]
        self.assertEqual(list(buttons), expected_order)
        expected_labels = {
            "EE01": "EE01 JFET Fixed",
            "EE02": "EE02 JFET Self",
            "EE03": "EE03 JFET Divider",
            "EE04": "EE04 d-MOSFET Fixed",
            "EE05": "EE05 d-MOSFET Self",
            "EE06": "EE06 d-MOSFET Divider",
            "EE07": "EE07 e-MOSFET Fixed",
            "EE08": "EE08 e-MOSFET Divider",
            "EE09": "EE09 e-MOSFET Feedback",
        }
        self.assertEqual(buttons, expected_labels)


class AnalyzeApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def post_case(self, case_id: str, **overrides):
        params = copy.deepcopy(CASES[case_id])
        params.update(overrides)
        return self.client.post("/api/analyze", json=params)

    def test_all_nine_cases_return_success_and_asset_urls(self) -> None:
        for case_id in CASES:
            with self.subTest(case=case_id):
                response = self.post_case(case_id)
                self.assertEqual(response.status_code, 200)
                body = response.get_json()
                self.assertTrue(body["ok"])
                data = body["data"]
                self.assertEqual(data["case_ref"], case_id)
                self.assertEqual(data["qpoint"]["status"], "model_valid")
                self.assertTrue(data["qpoint"]["model_valid"])
                self.assertIn("vg_v", data["node_voltages"])
                self.assertTrue(data["explanation"])
                self.assertTrue(
                    data["plot_urls"]["transfer"].startswith(
                        "/plot_transfer.png?"
                    )
                )
                self.assertTrue(
                    data["plot_urls"]["loadline"].startswith(
                        "/plot_loadline.png?"
                    )
                )
                self.assertTrue(
                    data["schematic_url"].startswith("/schematic.svg?")
                )

    def test_form_encoded_request_is_also_accepted(self) -> None:
        params = copy.deepcopy(CASES["EE02"])
        response = self.client.post("/api/analyze", data=params)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_plot_urls_serve_png(self) -> None:
        for case_id in ("EE02", "EE07", "EE09"):
            with self.subTest(case=case_id):
                data = self.post_case(case_id).get_json()["data"]
                for name in ("transfer", "loadline"):
                    response = self.client.get(data["plot_urls"][name])
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.mimetype, "image/png")
                    self.assertTrue(response.data.startswith(PNG_SIGNATURE))

    def test_schematic_url_serves_svg(self) -> None:
        for case_id in ("EE03", "EE09"):
            with self.subTest(case=case_id):
                data = self.post_case(case_id).get_json()["data"]
                response = self.client.get(data["schematic_url"])
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, "image/svg+xml")
                svg = response.get_data(as_text=True)
                self.assertIn("<svg", svg)
                self.assertIn(f'data-case="{case_id}"', svg)

    def test_invalid_device_bias_pair_returns_400(self) -> None:
        response = self.post_case("EE08", bias="self")
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertFalse(body["ok"])
        self.assertIn("bias", body["errors"])
        self.assertTrue(body["message"])

    def test_missing_required_field_returns_400(self) -> None:
        params = copy.deepcopy(CASES["EE02"])
        del params["vdd"]
        response = self.client.post("/api/analyze", json=params)
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertFalse(body["ok"])
        self.assertIn("vdd", body["errors"])

    def test_non_numeric_field_returns_400(self) -> None:
        response = self.post_case("EE02", rd="abc")
        self.assertEqual(response.status_code, 400)
        self.assertIn("rd", response.get_json()["errors"])

    def test_overflow_returns_400_with_result_error(self) -> None:
        response = self.post_case("EE02", vdd=1e308, rd=1e308)
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertFalse(body["ok"])
        self.assertIn("result", body["errors"])
        self.assertIn("ขอบเขตตัวเลข", body["message"])

    def test_malformed_json_returns_400(self) -> None:
        response = self.client.post(
            "/api/analyze", data="{not json", content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertFalse(body["ok"])
        self.assertTrue(body["message"])

    def test_non_object_json_returns_400(self) -> None:
        response = self.client.post("/api/analyze", json=["not", "an", "object"])
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])

    def test_emos_cutoff_response_is_200_with_cutoff_status(self) -> None:
        response = self.post_case("EE07", vg=1.5)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["qpoint"]["status"], "cutoff")
        self.assertFalse(data["qpoint"]["model_valid"])
        self.assertTrue(data["qpoint"]["warnings"])

    def test_jfet_model_limit_response_is_200_without_fake_qpoint(self) -> None:
        response = self.post_case("EE01", vg=1)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["qpoint"]["status"], "model_limit")
        self.assertIsNone(data["qpoint"]["idq_ma"])
        self.assertFalse(data["qpoint"]["model_valid"])


class Lab6PlotAndSchematicRoutesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_plot_transfer_png_valid(self) -> None:
        response = self.client.get(
            "/plot_transfer.png?device=jfet&bias=self&vdd=15&rd=2&rs=1"
            "&idss=8&vp=-4"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertTrue(response.data.startswith(PNG_SIGNATURE))

    def test_plot_loadline_png_valid(self) -> None:
        response = self.client.get(
            "/plot_loadline.png?device=emos&bias=feedback&vdd=12&rd=2&rs=0"
            "&rg=1000&vt=2&k=1"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertTrue(response.data.startswith(PNG_SIGNATURE))

    def test_schematic_svg_valid(self) -> None:
        response = self.client.get(
            "/schematic.svg?device=dmos&bias=divider&vdd=15&rd=0.5&rs=0.2"
            "&r1=400&r2=100&idss=8&vp=-4"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/svg+xml")
        self.assertIn('data-symbol="dmos"', response.get_data(as_text=True))

    def test_invalid_plot_requests_return_400_not_image(self) -> None:
        for path in (
            "/plot_transfer.png?device=jfet&bias=self&vdd=15&rd=2&rs=1"
            "&idss=8&vp=4",
            "/plot_loadline.png?device=emos&bias=self",
            "/schematic.svg?device=jfet&bias=divider&vdd=15&rd=2&rs=1"
            "&r1=400&idss=8&vp=-4",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 400)
                self.assertNotEqual(response.mimetype, "image/png")
                self.assertNotEqual(response.mimetype, "image/svg+xml")


if __name__ == "__main__":
    unittest.main()
