"""Web interface tests for the JFET analyzer (Flask test client)."""

import unittest

from app import app


J4_FORM = {
    "idss": "8",
    "vp": "-4",
    "vgs": "",
    "vdd": "15",
    "rd": "2",
    "rs": "1",
}


class WebPageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_index_renders_lab06_form_and_links(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('lang="th"', html)
        self.assertIn('id="analyzer-form"', html)
        self.assertIn('name="device"', html)
        self.assertIn('name="bias"', html)
        self.assertIn('name="idss"', html)
        self.assertIn('name="vp"', html)
        self.assertIn('name="vdd"', html)
        self.assertIn('name="rd"', html)
        self.assertIn('name="rs"', html)
        self.assertIn("/static/style.css", html)
        self.assertIn("/static/app.js", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)


class CalculateApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def post(self, **overrides):
        form = dict(J4_FORM)
        form.update(overrides)
        return self.client.post("/calculate", data=form)

    def test_j4_qpoint_in_saturation(self) -> None:
        response = self.post()
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body["ok"])
        data = body["data"]
        self.assertIsNone(data["transfer"])
        qpoint = data["qpoint"]
        self.assertTrue(qpoint["converged"])
        self.assertAlmostEqual(qpoint["idq_ma"], 2.0, places=9)
        self.assertAlmostEqual(qpoint["vgsq_v"], -2.0, places=9)
        self.assertAlmostEqual(qpoint["vdsq_v"], 9.0, places=9)
        self.assertAlmostEqual(qpoint["saturation_limit_v"], 2.0, places=9)
        self.assertTrue(qpoint["in_saturation"])
        self.assertEqual(qpoint["status"], "saturation")
        self.assertEqual(data["warnings"], [])
        self.assertTrue(data["plot_url"].startswith("/plot.png?"))

    def test_j5_vdd6_warns_instead_of_false_success(self) -> None:
        response = self.post(vdd="6")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        qpoint = data["qpoint"]
        self.assertAlmostEqual(qpoint["vdsq_v"], 0.0, places=9)
        self.assertFalse(qpoint["in_saturation"])
        self.assertEqual(qpoint["status"], "not_saturation")
        self.assertEqual(len(data["warnings"]), 1)
        self.assertIn("WARNING", "WARNING: " + data["warnings"][0])

    def test_j1_vgs_zero_gives_idss(self) -> None:
        response = self.post(vgs="0")
        self.assertEqual(response.status_code, 200)
        transfer = response.get_json()["data"]["transfer"]
        self.assertAlmostEqual(transfer["vgs_v"], 0.0, places=12)
        self.assertAlmostEqual(transfer["id_ma"], 8.0, places=9)
        self.assertEqual(transfer["region"], "saturation")

    def test_j3_vgs_minus_two(self) -> None:
        response = self.post(vgs="-2")
        transfer = response.get_json()["data"]["transfer"]
        self.assertAlmostEqual(transfer["id_ma"], 2.0, places=9)

    def test_j2_vgs_at_vp_is_cutoff(self) -> None:
        response = self.post(vgs="-4")
        transfer = response.get_json()["data"]["transfer"]
        self.assertAlmostEqual(transfer["id_ma"], 0.0, places=12)
        self.assertEqual(transfer["region"], "cutoff")

    def test_j6_positive_vp_rejected(self) -> None:
        response = self.post(vp="4")
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertFalse(body["ok"])
        self.assertIn("vp", body["errors"])

    def test_positive_vgs_rejected(self) -> None:
        response = self.post(vgs="1")
        self.assertEqual(response.status_code, 400)
        self.assertIn("vgs", response.get_json()["errors"])

    def test_missing_idss_rejected(self) -> None:
        response = self.post(idss="")
        self.assertEqual(response.status_code, 400)
        self.assertIn("idss", response.get_json()["errors"])

    def test_non_numeric_rejected(self) -> None:
        response = self.post(rd="abc")
        self.assertEqual(response.status_code, 400)
        self.assertIn("rd", response.get_json()["errors"])

    def test_zero_rs_rejected(self) -> None:
        response = self.post(rs="0")
        self.assertEqual(response.status_code, 400)
        self.assertIn("rs", response.get_json()["errors"])

    def test_overflow_after_unit_conversion_rejected(self) -> None:
        response = self.post(rs="1e308")
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertFalse(body["ok"])
        self.assertIn("ขอบเขตตัวเลข", body["message"])

    def test_plot_url_serves_png(self) -> None:
        plot_url = self.post(vgs="0").get_json()["data"]["plot_url"]
        response = self.client.get(plot_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertTrue(response.data.startswith(b"\x89PNG\r\n\x1a\n"))


class PlotEndpointTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_plot_png_valid(self) -> None:
        response = self.client.get(
            "/plot.png?idss=8&vp=-4&vgs=-2&vdd=15&rd=2&rs=1"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertTrue(response.data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_plot_png_without_vgs(self) -> None:
        response = self.client.get("/plot.png?idss=8&vp=-4&vdd=15&rd=2&rs=1")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_plot_png_invalid_returns_400(self) -> None:
        response = self.client.get("/plot.png?idss=8&vp=4&vdd=15&rd=2&rs=1")
        self.assertEqual(response.status_code, 400)
        self.assertNotEqual(response.mimetype, "image/png")


if __name__ == "__main__":
    unittest.main()
