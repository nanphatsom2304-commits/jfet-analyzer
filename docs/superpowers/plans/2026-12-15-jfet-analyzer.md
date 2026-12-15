# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CLI ที่คำนวณ Transfer Curve ตาม Shockley, หา Q-point ของ Self-Bias ด้วย Bisection, ตรวจ Saturation และบันทึกกราฟ PNG พร้อมหน่วยครบ

**Architecture:** แยก 4 ชั้นชัดเจน — `units` (แปลง/จัดรูปแบบหน่วย), `jfet_model` (ฟิสิกส์ Transfer), `self_bias` (แก้สมการ Q-point + ตรวจ region), `plot` + `cli` (แสดงผล). ทุกฟังก์ชันฟิสิกส์รับ SI (A, V, Ω) และแปลงจาก mA/kΩ ที่ `cli` จุดเดียว

**Tech Stack:** Python 3.10+ (ทดสอบบน 3.15.2), standard library, matplotlib (Agg backend), unittest

**Spec:** `docs/design.md` (อนุมัติแล้ว 15/12/2569) + `docs/ideas.md`

## Global Constraints

- หน่วย interface: **mA, kΩ, V** เท่านั้น; SI (A, Ω) ใช้ภายในฟังก์ชันฟิสิกส์
- dependencies: standard library + matplotlib; ห้ามใช้ SciPy/NumPy/Pandas/Flask; ห้ามต่อ network
- ข้อความ error/warning เป็นภาษาไทย อ่านแล้วรู้ว่าต้องแก้อะไร
- exit code: `0` = สำเร็จ (แม้มี WARNING), `2` = input ไม่ถูกต้อง (ไม่มีผลลัพธ์พิมพ์ออกมา)
- hint type ทุกฟังก์ชัน + docstring ระบุหน่วย; ฟังก์ชัน ≤ ~25 บรรทัด
- matplotlib ต้องเรียก `matplotlib.use("Agg")` ก่อน import pyplot
- **agent ห้ามรัน `git add` / `git commit` / `git push`** — จบแต่ละ task ให้ hand-off รายชื่อไฟล์ + ข้อความ commit ให้นักศึกษา commit เอง
- รัน test ด้วย `py -m unittest discover -s tests -t . -v` (ถ้าเครื่องไหน `python` ใช้ได้ให้ใช้ `python` แทน `py`)

## Review Focus

1. `V_GS` เท่ากับ `V_P` พอดี (ขอบ Cutoff) และมากกว่า `V_P` อยู่ 1e-9 V — ต้องได้ 0.0 กับค่าบวกจิ๋ว ไม่ใช่ค่าลบ (Task 2)
2. `R_S` มหาศาล (อุปกรณ์เกือบ Cutoff) — ต้องไม่พิมพ์ Q-point ปกติเงียบ ๆ (Task 4)
3. ตัวเลขมหาศาลจนผลลัพธ์เป็น `inf`/`nan` — ต้องไม่พิมพ์เป็นค่าที่ใช้ได้ (Task 6)
4. ให้ `--vdd` มาแต่ขาด `--rd`/`--rs` — ต้อง error ไม่ใช่คำนวณด้วยค่าที่หายไป (Task 6)
5. `--idss abc` (ไม่ใช่ตัวเลข) — ต้อง exit 2 พร้อมข้อความอ่านรู้เรื่อง ไม่ใช่ traceback (Task 6)
6. `V_DS` เท่ากับ `V_GS − V_P` พอดี (ขอบ Saturation) — ต้อง PASS ตาม `>=` ไม่ใช่ FAIL เพราะเศษ float (Task 4)

---

### Task 1: โครงโปรเจกต์ + `units.py`

**Files:**
- Create: `.gitignore`, `src/__init__.py`, `tests/__init__.py`, `src/units.py`, `tests/test_jfet.py`

**Interfaces:**
- Produces: `units.ma_to_a(value_ma: float) -> float`, `units.kohm_to_ohm(value_kohm: float) -> float`, `units.fmt(value: float, unit: str, digits: int = 3) -> str`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_jfet.py`

```python
import unittest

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
```

- [ ] **Step 2: รัน test ให้เห็นว่าล้ม**

Run: `py -m unittest discover -s tests -t . -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src'`

- [ ] **Step 3: สร้างไฟล์โครง + implement**

`.gitignore`

```
__pycache__/
*.pyc
.venv/
.superpowers/
```

`src/__init__.py` และ `tests/__init__.py` เป็นไฟล์ว่าง

`src/units.py` — `ma_to_a` = หาร 1000, `kohm_to_ohm` = คูณ 1000, `fmt` = `f"{value:.{digits}f} {unit}"`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 4 tests ... OK`

- [ ] **Step 5: Commit (นักศึกษารันเอง)**

```
git add .gitignore src/__init__.py src/units.py tests/__init__.py tests/test_jfet.py
git commit -m "feat: add unit conversion helpers"
```

---

### Task 2: `shockley_current` + `classify`

**Files:**
- Create: `src/jfet_model.py`
- Modify: `tests/test_jfet.py` (เพิ่ม class ใหม่ต่อท้าย)

**Interfaces:**
- Consumes: ไม่มี
- Produces: `jfet_model.shockley_current(idss_a: float, vp_v: float, vgs_v: float) -> float`, `jfet_model.classify(vgs_v: float, vp_v: float) -> str`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
from src.jfet_model import classify, shockley_current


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
```

- [ ] **Step 2: รัน test ให้เห็นว่าล้ม**

Run: `py -m unittest discover -s tests -t . -v`
Expected: FAIL — `ImportError: cannot import name 'classify'`

- [ ] **Step 3: Implement `src/jfet_model.py`**

ลำดับการตรวจใน `shockley_current` (สำคัญ): 1) ถ้า `idss_a`, `vp_v`, `vgs_v` ไม่ finite → `ValueError` 2) ถ้า `vp_v >= 0` → `ValueError("VP ต้องน้อยกว่า 0 V")` 3) ถ้า `idss_a <= 0` → `ValueError` 4) ถ้า `vgs_v <= vp_v` → `return 0.0` 5) ถ้า `vgs_v > 0` → `ValueError` 6) คืน `idss_a * (1 - vgs_v / vp_v) ** 2`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 13 tests ... OK`

- [ ] **Step 5: Commit**

```
git add src/jfet_model.py tests/test_jfet.py
git commit -m "feat: add shockley transfer model"
```

---

### Task 3: `transfer_curve`

**Files:**
- Modify: `src/jfet_model.py`, `tests/test_jfet.py`

**Interfaces:**
- Consumes: `shockley_current`
- Produces: `transfer_curve(idss_a: float, vp_v: float, samples: int = 201) -> list[tuple[float, float]]` — คืน `(vgs_v, id_a)` เรียงจาก `V_P` ถึง 0 V

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
from src.jfet_model import transfer_curve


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
```

- [ ] **Step 2: รัน test ให้เห็นว่าล้ม**

Run: `py -m unittest discover -s tests -t . -v`
Expected: FAIL — `ImportError: cannot import name 'transfer_curve'`

- [ ] **Step 3: Implement**

ตรวจ `samples < 2` → `ValueError("samples ต้องมีอย่างน้อย 2 จุด")` แล้วสร้าง `samples` จุดเท่ากันจาก `vp_v` ถึง `0.0` ด้วย loop (จุดแรกต้องเป็น `vp_v` เป๊ะ จุดสุดท้าย `0.0` เป๊ะ) ใช้ `shockley_current` ต่อจุด

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 17 tests ... OK`

- [ ] **Step 5: Commit**

```
git add src/jfet_model.py tests/test_jfet.py
git commit -m "feat: sample transfer curve"
```

---

### Task 4: `solve_self_bias` (Bisection + region check)

**Files:**
- Create: `src/self_bias.py`
- Modify: `tests/test_jfet.py`

**Interfaces:**
- Consumes: ไม่มี (คำนวณเองจาก SI)
- Produces:
  - `SelfBiasResult` dataclass: `idq_a: float`, `vgsq_v: float`, `vdsq_v: float`, `saturation_limit_v: float`, `in_saturation: bool`, `converged: bool`, `warnings: list[str]`
  - `solve_self_bias(vdd_v: float, rd_ohm: float, rs_ohm: float, idss_a: float, vp_v: float) -> SelfBiasResult`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
from src.self_bias import solve_self_bias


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
```

- [ ] **Step 2: รัน test ให้เห็นว่าล้ม**

Run: `py -m unittest discover -s tests -t . -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.self_bias'`

- [ ] **Step 3: Implement `src/self_bias.py`**

Algorithm (จาก design §8):

1. `hi = min(idss_a, abs(vp_v) / rs_ohm)`; ถ้า `hi <= 0` → `converged=False`
2. Bisection `[0, hi]` สูงสุด 200 รอบ หรือจน `hi - lo < 1e-12`
   `f(x) = x - idss_a * (1 + x * rs_ohm / vp_v) ** 2`
   (ถ้า `f(mid) < 0` → `lo = mid`; ไม่งั้น `hi = mid`)
3. `idq = (lo + hi) / 2`; ตรวจซ้ำ `abs(f(idq)) <= 1e-9`, `0 < idq <= hi`, `vp_v <= vgsq <= 0` → ถ้าไม่ผ่าน `converged=False`
4. `vgsq = -idq * rs_ohm`; `vdsq = vdd_v - idq * (rd_ohm + rs_ohm)`; `limit = vgsq - vp_v`
5. `in_saturation = vdsq >= limit - 1e-12` (tolerance กันเศษ float ที่ขอบ)
6. warnings (รายการ `str` ภาษาไทย/อังกฤษตาม design §5.3–5.4):
   - ถ้าไม่ `in_saturation` → `"VDS < VGS - VP: the JFET is not in saturation, so the Shockley saturation model does not apply; these numbers are not a valid Q-point."`
   - ถ้า `vdsq < -1e-12` → เพิ่ม `"VDS <= 0 V: the circuit cannot supply the calculated current."`
   - ถ้า `idq < 1e-6 * idss_a` → เพิ่ม `"IDQ is close to Cutoff: RS may be too large."`
   - ถ้าไม่ `converged` → `["ไม่พบจุดทำงานในช่วง VP <= VGS <= 0"]`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 23 tests ... OK`

- [ ] **Step 5: Commit**

```
git add src/self_bias.py tests/test_jfet.py
git commit -m "feat: solve self-bias q-point with bisection"
```

---

### Task 5: `plot.py`

**Files:**
- Create: `src/plot.py`
- Modify: `tests/test_jfet.py`

**Interfaces:**
- Consumes: `transfer_curve` output
- Produces: `plot_transfer(curve: list[tuple[float, float]], path: str, *, qpoint: tuple[float, float] | None = None, hand_point: tuple[float, float] | None = None, title: str = "N-channel JFET Transfer Characteristic") -> "matplotlib.figure.Figure"` — `qpoint`/`hand_point` เป็น `(vgs_v, id_a)`; สร้างโฟลเดอร์ปลายทางถ้ายังไม่มี; บันทึก PNG

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
import os
import tempfile

from src.jfet_model import transfer_curve
from src.plot import plot_transfer


class PlotTest(unittest.TestCase):
    def test_writes_png_with_labels(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "curve.png")
            figure = plot_transfer(transfer_curve(0.008, -4.0), path)
            axes = figure.axes[0]
            self.assertEqual(axes.get_xlabel(), "VGS (V)")
            self.assertEqual(axes.get_ylabel(), "ID (mA)")
            self.assertTrue(os.path.getsize(path) > 5000)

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
```

- [ ] **Step 2: รัน test ให้เห็นว่าล้ม**

Run: `py -m unittest discover -s tests -t . -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.plot'`

- [ ] **Step 3: Implement**

`matplotlib.use("Agg")` ก่อน `import matplotlib.pyplot as plt` — แปลง `id_a * 1000` เป็น mA, วาดเส้นโค้งหลัก, `axvspan(vp, 0)` แรเงาช่วงที่แบบจำลองใช้ได้, grid, title, legend; marker `o` = Q-point (label `"Q-point"`), marker `x` = hand point (label `"hand check"`); `savefig(path, dpi=150, bbox_inches="tight")`; `plt.close(figure)`; คืน `figure`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 27 tests ... OK`

- [ ] **Step 5: Commit**

```
git add src/plot.py tests/test_jfet.py
git commit -m "feat: plot transfer curve to png"
```

---

### Task 6: `cli.py` (argparse + validation + output)

**Files:**
- Create: `src/cli.py`
- Modify: `tests/test_jfet.py`

**Interfaces:**
- Consumes: `units.*`, `jfet_model.*`, `self_bias.solve_self_bias`, `plot.plot_transfer`
- Produces: `cli.main(argv: list[str] | None = None) -> int` (argv None → `sys.argv[1:]`)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
import contextlib
import io

from src import cli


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

    def test_overflowing_values_rejected(self) -> None:
        code, _, err = run_cli(["--idss", "8", "--vp", "-4", "--vdd", "1e400",
                                "--rd", "2", "--rs", "1", "--plot", self.plot])
        self.assertEqual(code, 2)
        self.assertIn("ขอบเขต", err)

    def test_creates_plot_file(self) -> None:
        run_cli(["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1",
                 "--plot", self.plot])
        self.assertTrue(os.path.getsize(self.plot) > 5000)
```

- [ ] **Step 2: รัน test ให้เห็นว่าล้ม**

Run: `py -m unittest discover -s tests -t . -v`
Expected: FAIL — `ImportError: cannot import name 'cli'`

- [ ] **Step 3: Implement `src/cli.py`**

- argparse: `--idss`, `--vp`, `--vgs`, `--vdd`, `--rd`, `--rs` เป็น `float` โดยใช้ type wrapper ที่โยน `argparse.ArgumentTypeError("ต้องเป็นตัวเลข")`; `--plot` ค่าเริ่มต้น `outputs/transfer_curve.png`; `--samples` ค่าเริ่มต้น 201; **ไม่ใส่ `required=True`** เพื่อให้ข้อความ error เป็นภาษาไทยเอง
- ตรวจลำดับ: มี `--idss`? มี `--vp`? → ทุกค่าที่รับมาต้อง `math.isfinite` (ไม่ finite → `ค่าที่ให้เกินขอบเขตตัวเลข`) → `vp >= 0` → `idss <= 0` → ถ้ามี `--vdd/--rd/--rs` ต้องครบทั้งสาม (ข้อความระบุ flag ที่ขาด เช่น `ขาด --rd, --rs`) → `vdd > 0`, `rd >= 0`, `rs > 0` → ถ้ามี `--vgs` และ `vgs > 0` → error (พิมพ์ `stderr`, คืน 2, **ไม่คำนวณอะไรเลย**) ข้อความทุกข้อความต้องมีชื่อ flag อยู่ในนั้น (เช่น `ขาด --idss (ต้องระบุ IDSS เป็น mA)`)
- คำนวณ: `shockley_current(ma_to_a(idss), vp, vgs)` ถ้ามี `--vgs`; `transfer_curve(...)`; `solve_self_bias(...)` ถ้าครบสามตัว; ใช้ `classify` เลือกข้อความ `[Saturation]` / `[Cutoff]` ของจุดเดี่ยว
- ถ้าผลลัพธ์ตัวใดไม่ finite → `stderr "ค่าที่ให้ทำให้ผลลัพธ์เกินขอบเขตตัวเลข"`, คืน 2
- พิมพ์บล็อกตาม design §5.3 (Transfer → Self-Bias → Hand Check → `Plot saved: <path>`), `PASS`/`FAIL` จาก `in_saturation`, `WARNING:` นำหน้าทุก warning
- Hand Check: เทียบ `vgsq_v`/`idq_a` กับจุดที่ป้อน tolerance 1e-6 mA และ 1e-6 V → `MATCH` หรือ `DIFFERS` พร้อมผลต่าง
- `plot_transfer(curve, args.plot, qpoint=..., hand_point=...)` โดยส่ง `qpoint` เฉพาะเมื่อ `converged`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 40 tests ... OK`

- [ ] **Step 5: Commit**

```
git add src/cli.py tests/test_jfet.py
git commit -m "feat: add cli with input validation and warnings"
```

---

### Task 7: README + `docs/validation.md` + หลักฐานการรัน

**Files:**
- Create: `README.md`, `docs/validation.md`, `outputs/transfer_curve.png`

**Interfaces:**
- Consumes: CLI จาก Task 6

- [ ] **Step 1: รันเคสจริงทั้งชุดและเก็บ output**

```bash
py -m src.cli --idss 8 --vp -4 --vgs 0 --plot outputs/transfer_curve.png
py -m src.cli --idss 8 --vp -4 --vgs -2 --plot outputs/transfer_curve.png
py -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --plot outputs/transfer_curve.png
py -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1 --plot outputs/transfer_curve.png
py -m src.cli --idss 8 --vp 4 --plot outputs/transfer_curve.png
echo "exit=$?"
```

Expected: สี่คำสั่งแรก exit 0 และค่าตรง AC-01/AC-03/AC-04/AC-05; คำสั่งที่ห้า exit 2 พร้อมข้อความ VP

- [ ] **Step 2: เขียน `docs/validation.md`**

ตาราง J1–J6: `Input | Expected (คิดมือ) | Observed (โปรแกรม) | PASS/FAIL` ต้องมี J1, J3, J4, J5 ครบ
แต่ละเคสระบุสมการ/เงื่อนไขที่ใช้ตรวจ (Shockley, Cutoff, Self-Bias, `V_DS >= V_GS - V_P`) และแนบ output จริง

- [ ] **Step 3: เขียน `README.md`**

ติดตั้ง (`py -m pip install matplotlib`) + คำสั่งรันทั้ง 6 เคส + ตัวอย่าง output J4/J5 + โครงไฟล์ + ข้อจำกัดแบบจำลอง (V_P < 0, V_P ≤ V_GS ≤ 0, Saturation) + หมายเหตุ `py` vs `python`

- [ ] **Step 4: รัน test ทั้งหมด + ตรวจไฟล์กราฟ**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 40 tests ... OK`; เปิด `outputs/transfer_curve.png` เห็นแกน `VGS (V)` / `ID (mA)` และจุด Q

- [ ] **Step 5: Commit**

```
git add README.md docs/validation.md outputs/transfer_curve.png
git commit -m "docs: add readme and validation evidence"
```

---

## Verification ก่อนส่ง (Step 8 ของโจทย์)

- [ ] `py -m unittest discover -s tests -t . -v` → OK ทั้งหมด
- [ ] `docs/validation.md` มี J1, J3, J4, J5 (และ J2, J6) พร้อม PASS/FAIL
- [ ] `outputs/transfer_curve.png` เปิดได้ มีหน่วยบนแกน
- [ ] `docs/ideas.md` มี Before AI + AI Review
- [ ] `docs/design.md` มี diagram + "Design reviewed and approved by me"
- [ ] นักศึกษา commit + push + คัดลอก SHA จาก `git rev-parse HEAD` ไปส่ง Moodle
