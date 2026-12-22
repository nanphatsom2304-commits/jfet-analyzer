"""Engineering tests for the Lab 06 FET bias analyzer (EE01–EE09)."""

import math
import unittest

from src.fet_analysis import InputError, analyze, normalize_inputs

CASES = {
    "EE01": dict(device="jfet", bias="fixed", vdd=15, rd=2, rs=0, vg=-2,
                 idss=8, vp=-4),
    "EE02": dict(device="jfet", bias="self", vdd=15, rd=2, rs=1, rg=1000,
                 idss=8, vp=-4),
    "EE03": dict(device="jfet", bias="divider", vdd=15, rd=1, rs=1,
                 r1=400, r2=100, idss=8, vp=-4),
    "EE04": dict(device="dmos", bias="fixed", vdd=15, rd=0.5, rs=0, vg=1,
                 idss=8, vp=-4),
    "EE05": dict(device="dmos", bias="self", vdd=15, rd=1, rs=1, rg=1000,
                 idss=8, vp=-4),
    "EE06": dict(device="dmos", bias="divider", vdd=15, rd=0.5, rs=0.2,
                 r1=400, r2=100, idss=8, vp=-4),
    "EE07": dict(device="emos", bias="fixed", vdd=15, rd=2, rs=0, vg=4,
                 vt=2, k=1),
    "EE08": dict(device="emos", bias="divider", vdd=15, rd=2, rs=0.5,
                 r1=200, r2=100, vt=2, k=0.5),
    "EE09": dict(device="emos", bias="feedback", vdd=12, rd=2, rs=0,
                 rg=1000, vt=2, k=1),
}

# Values derived by hand from the equations in docs/lab06_design.md.
EXPECTED = {
    "EE01": dict(id=2.0, vgs=-2.0, vds=11.0, vg=-2.0, vs=0.0, vd=11.0,
                 limit=2.0),
    "EE02": dict(id=2.0, vgs=-2.0, vds=9.0, vg=0.0, vs=2.0, vd=11.0,
                 limit=2.0),
    "EE03": dict(id=3.0 - (-5 + math.sqrt(15)),
                 vgs=-5 + math.sqrt(15),
                 vds=15 - (3.0 - (-5 + math.sqrt(15))) * 2,
                 vg=3.0,
                 vs=3.0 - (-5 + math.sqrt(15)),
                 vd=15 - (3.0 - (-5 + math.sqrt(15))),
                 limit=(-5 + math.sqrt(15)) + 4),
    "EE04": dict(id=12.5, vgs=1.0, vds=8.75, vg=1.0, vs=0.0, vd=8.75,
                 limit=5.0),
    "EE05": dict(id=2.0, vgs=-2.0, vds=11.0, vg=0.0, vs=2.0, vd=13.0,
                 limit=2.0),
    "EE06": dict(id=15 - 5 * (-9 + math.sqrt(95)),
                 vgs=-9 + math.sqrt(95),
                 vds=15 - (15 - 5 * (-9 + math.sqrt(95))) * 0.7,
                 vg=3.0,
                 vs=(15 - 5 * (-9 + math.sqrt(95))) * 0.2,
                 vd=15 - (15 - 5 * (-9 + math.sqrt(95))) * 0.5,
                 limit=(-9 + math.sqrt(95)) + 4),
    "EE07": dict(id=4.0, vgs=4.0, vds=7.0, vg=4.0, vs=0.0, vd=7.0,
                 limit=2.0),
    "EE08": dict(id=2.0, vgs=4.0, vds=10.0, vg=5.0, vs=1.0, vd=11.0,
                 limit=2.0),
    "EE09": dict(id=4.0, vgs=4.0, vds=4.0, vg=4.0, vs=0.0, vd=4.0,
                 limit=2.0),
}


def run_case(case_id: str, **overrides):
    params = dict(CASES[case_id])
    params.update(overrides)
    return analyze(params)


class CoverageTest(unittest.TestCase):
    def test_all_nine_cases_converge_and_match_hand_calculation(self) -> None:
        for case_id, expected in EXPECTED.items():
            with self.subTest(case=case_id):
                data = run_case(case_id)
                self.assertEqual(data["case_ref"], case_id)
                qp = data["qpoint"]
                self.assertEqual(qp["status"], "model_valid")
                self.assertTrue(qp["model_valid"])
                self.assertTrue(qp["saturation_checked"])
                self.assertTrue(qp["in_saturation"])
                self.assertEqual(qp["warnings"], [])
                self.assertAlmostEqual(qp["idq_ma"], expected["id"], places=7)
                self.assertAlmostEqual(qp["vgsq_v"], expected["vgs"], places=7)
                self.assertAlmostEqual(qp["vdsq_v"], expected["vds"], places=7)
                self.assertAlmostEqual(qp["saturation_limit_v"],
                                       expected["limit"], places=7)
                nodes = data["node_voltages"]
                self.assertAlmostEqual(nodes["vg_v"], expected["vg"], places=7)
                self.assertAlmostEqual(nodes["vs_v"], expected["vs"], places=7)
                self.assertAlmostEqual(nodes["vd_v"], expected["vd"], places=7)
                self.assertAlmostEqual(nodes["vgs_v"], expected["vgs"], places=7)
                self.assertAlmostEqual(nodes["vds_v"], expected["vds"], places=7)

    def test_all_nine_cases_have_labels_units_and_explanation(self) -> None:
        for case_id in CASES:
            with self.subTest(case=case_id):
                data = run_case(case_id)
                self.assertTrue(data["device_label"])
                self.assertTrue(data["bias_label"])
                self.assertTrue(data["explanation"])
                text = "\n".join(data["explanation"])
                self.assertIn("VDS", text)
                self.assertIn("PASS", text)
                self.assertIn("mA", text)

    def test_node_voltages_are_self_consistent(self) -> None:
        for case_id in CASES:
            with self.subTest(case=case_id):
                data = run_case(case_id)
                nodes = data["node_voltages"]
                self.assertAlmostEqual(
                    nodes["vgs_v"], nodes["vg_v"] - nodes["vs_v"], places=9
                )
                self.assertAlmostEqual(
                    nodes["vds_v"], nodes["vd_v"] - nodes["vs_v"], places=9
                )

    def test_jfet_self_bias_matches_lab5_answer(self) -> None:
        data = run_case("EE02")
        self.assertAlmostEqual(data["qpoint"]["idq_ma"], 2.0, places=9)
        self.assertAlmostEqual(data["qpoint"]["vgsq_v"], -2.0, places=9)
        self.assertAlmostEqual(data["qpoint"]["vdsq_v"], 9.0, places=9)

    def test_normalized_inputs_keep_units_and_defaults(self) -> None:
        data = analyze({"device": "jfet", "bias": "self", "vdd": "15",
                        "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
        inputs = data["inputs"]
        self.assertAlmostEqual(inputs["vdd_v"], 15.0)
        self.assertAlmostEqual(inputs["rg_kohm"], 1000.0)
        self.assertEqual(inputs["rs_kohm"], 1.0)


class RegionAndLimitTest(unittest.TestCase):
    def test_ee02_low_vdd_fails_saturation_with_warning(self) -> None:
        data = run_case("EE02", vdd=6)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "region_fail")
        self.assertFalse(qp["model_valid"])
        self.assertTrue(qp["saturation_checked"])
        self.assertFalse(qp["in_saturation"])
        self.assertAlmostEqual(qp["vdsq_v"], 0.0, places=9)
        self.assertAlmostEqual(qp["saturation_limit_v"], 2.0, places=9)
        self.assertEqual(len(qp["warnings"]), 1)
        self.assertIn("Saturation", qp["warnings"][0])
        self.assertIn("FAIL", "\n".join(data["explanation"]))

    def test_emos_region_fail_uses_threshold_limit(self) -> None:
        data = run_case("EE07", vdd=6)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "region_fail")
        self.assertFalse(qp["in_saturation"])
        self.assertAlmostEqual(qp["vdsq_v"], -2.0, places=9)
        self.assertAlmostEqual(qp["saturation_limit_v"], 2.0, places=9)
        self.assertIn("VGS - VT", qp["warnings"][0])

    def test_emos_fixed_below_threshold_is_cutoff(self) -> None:
        data = run_case("EE07", vg=1.5)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "cutoff")
        self.assertFalse(qp["model_valid"])
        self.assertAlmostEqual(qp["idq_ma"], 0.0, places=12)
        self.assertAlmostEqual(qp["vgsq_v"], 1.5, places=9)
        self.assertAlmostEqual(qp["vdsq_v"], 15.0, places=9)
        self.assertIsNone(qp["in_saturation"])
        self.assertIsNone(qp["saturation_limit_v"])
        self.assertAlmostEqual(data["node_voltages"]["vd_v"], 15.0, places=9)
        self.assertIn("Cutoff", "\n".join(data["explanation"]))

    def test_jfet_fixed_below_vp_is_cutoff(self) -> None:
        data = run_case("EE01", vg=-5)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "cutoff")
        self.assertAlmostEqual(qp["idq_ma"], 0.0, places=12)
        self.assertAlmostEqual(qp["vgsq_v"], -5.0, places=9)
        self.assertAlmostEqual(qp["vdsq_v"], 15.0, places=9)

    def test_dmos_fixed_below_vp_is_cutoff(self) -> None:
        data = run_case("EE04", vg=-5)
        self.assertEqual(data["qpoint"]["status"], "cutoff")
        self.assertAlmostEqual(data["qpoint"]["idq_ma"], 0.0, places=12)

    def test_dmos_fixed_positive_and_zero_vgs_allowed(self) -> None:
        positive = run_case("EE04", vg=1)
        zero = run_case("EE04", vg=0)
        self.assertEqual(positive["qpoint"]["status"], "model_valid")
        self.assertEqual(zero["qpoint"]["status"], "model_valid")
        self.assertAlmostEqual(zero["qpoint"]["idq_ma"], 8.0, places=9)

    def test_jfet_fixed_positive_vg_is_model_limit(self) -> None:
        data = run_case("EE01", vg=1)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "model_limit")
        self.assertFalse(qp["model_valid"])
        self.assertIsNone(qp["idq_ma"])
        self.assertIsNone(qp["vgsq_v"])
        self.assertIsNone(qp["vdsq_v"])
        self.assertEqual(len(qp["warnings"]), 1)
        self.assertIn("VGS", qp["warnings"][0])
        self.assertIsNone(data["node_voltages"]["vg_v"])

    def test_jfet_divider_root_outside_model_is_model_limit(self) -> None:
        # VG = 15*100/250 = 6 V, RS = 0.5 kOhm -> intersection needs VGS > 0
        data = run_case("EE03", r1=150, r2=100, rs=0.5)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "model_limit")
        self.assertIsNone(qp["idq_ma"])
        self.assertIn("VGS", qp["warnings"][0])


class SensitivityTest(unittest.TestCase):
    def test_increasing_rs_in_self_bias_lowers_id(self) -> None:
        low = run_case("EE02", rs=1)
        high = run_case("EE02", rs=2)
        self.assertLess(high["qpoint"]["idq_ma"], low["qpoint"]["idq_ma"])
        self.assertLess(high["qpoint"]["vgsq_v"], low["qpoint"]["vgsq_v"])

    def test_increasing_vg_in_emos_fixed_raises_id(self) -> None:
        low = run_case("EE07", vg=4)
        high = run_case("EE07", vg=5)
        self.assertGreater(high["qpoint"]["idq_ma"], low["qpoint"]["idq_ma"])

    def test_increasing_vt_in_emos_divider_lowers_id(self) -> None:
        low = run_case("EE08", vt=2)
        high = run_case("EE08", vt=3)
        self.assertLess(high["qpoint"]["idq_ma"], low["qpoint"]["idq_ma"])

    def test_increasing_rs_in_divider_lowers_id(self) -> None:
        low = run_case("EE06", rs=0.2)
        high = run_case("EE06", rs=0.5)
        self.assertLess(high["qpoint"]["idq_ma"], low["qpoint"]["idq_ma"])

    def test_increasing_vdd_raises_vds_but_not_id(self) -> None:
        low = run_case("EE02", vdd=15)
        high = run_case("EE02", vdd=20)
        self.assertAlmostEqual(high["qpoint"]["idq_ma"],
                               low["qpoint"]["idq_ma"], places=9)
        self.assertAlmostEqual(high["qpoint"]["vdsq_v"] - 5.0,
                               low["qpoint"]["vdsq_v"], places=9)


class ValidationTest(unittest.TestCase):
    def test_invalid_device_bias_pair(self) -> None:
        with self.assertRaises(InputError) as ctx:
            analyze({"device": "emos", "bias": "self", "vdd": 15, "rd": 2,
                     "rs": 1, "vt": 2, "k": 1})
        self.assertIn("bias", ctx.exception.errors)

    def test_unknown_device(self) -> None:
        with self.assertRaises(InputError) as ctx:
            analyze({"device": "mesfet", "bias": "self", "vdd": 15, "rd": 2,
                     "rs": 1})
        self.assertIn("device", ctx.exception.errors)

    def test_vp_must_be_negative(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", vp=4)
        self.assertIn("vp", ctx.exception.errors)

    def test_idss_must_be_positive(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", idss=0)
        self.assertIn("idss", ctx.exception.errors)

    def test_self_bias_requires_positive_rs(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", rs=0)
        self.assertIn("rs", ctx.exception.errors)

    def test_fixed_bias_rejects_nonzero_rs(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE01", rs=1)
        self.assertIn("rs", ctx.exception.errors)

    def test_divider_requires_r1_r2(self) -> None:
        params = dict(CASES["EE03"])
        del params["r1"]
        with self.assertRaises(InputError) as ctx:
            analyze(params)
        self.assertIn("r1", ctx.exception.errors)

    def test_fixed_requires_vg(self) -> None:
        params = dict(CASES["EE01"])
        del params["vg"]
        with self.assertRaises(InputError) as ctx:
            analyze(params)
        self.assertIn("vg", ctx.exception.errors)

    def test_emos_requires_positive_vt_and_k(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE07", vt=0)
        self.assertIn("vt", ctx.exception.errors)
        with self.assertRaises(InputError) as ctx:
            run_case("EE07", k=-1)
        self.assertIn("k", ctx.exception.errors)

    def test_non_numeric_and_non_finite_rejected(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", rd="abc")
        self.assertIn("rd", ctx.exception.errors)
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", rd=float("nan"))
        self.assertIn("rd", ctx.exception.errors)

    def test_negative_rd_rejected(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", rd=-1)
        self.assertIn("rd", ctx.exception.errors)

    def test_normalize_ignores_irrelevant_fields(self) -> None:
        values, errors = normalize_inputs(CASES["EE01"])
        self.assertEqual(errors, {})
        self.assertIsNone(values["r1_kohm"])
        self.assertIsNone(values["vt_v"])

    def test_overflow_after_calculation_is_rejected(self) -> None:
        with self.assertRaises(InputError) as ctx:
            run_case("EE02", vdd=1e308, rd=1e308)
        self.assertIn("result", ctx.exception.errors)

    def test_negative_vds_adds_second_warning(self) -> None:
        data = run_case("EE02", vdd=4)
        qp = data["qpoint"]
        self.assertEqual(qp["status"], "region_fail")
        self.assertAlmostEqual(qp["vdsq_v"], -2.0, places=9)
        self.assertEqual(len(qp["warnings"]), 2)


if __name__ == "__main__":
    unittest.main()
