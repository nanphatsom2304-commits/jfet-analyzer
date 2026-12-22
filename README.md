# jfet-analyzer

**เว็บแอป (ออนไลน์):** <https://jfet-analyzer.vercel.app/>
**Repository:** <https://github.com/nanphatsom2304-commits/jfet-analyzer>
**รันบนเครื่อง (Lab 06):** <http://127.0.0.1:5000/> — เปิดหลังรัน `py app.py`

เครื่องมือ Python + Flask สำหรับวิเคราะห์ **DC Q-point ของ N-channel FET 3 ตระกูล**
(JFET, d-MOSFET, e-MOSFET) ผ่านวงจรไบอัส **EE01–EE09** พร้อมกราฟ
**Transfer Characteristic + Bias Line** และ **DC Drain Load Line**, Schematic SVG,
คำอธิบายสมการ/การแทนค่า และการตรวจ Operating Region

โครงการนี้ต่อยอดจาก **Lab 05** (CLI + Self-Bias ของ JFET) — ฟีเจอร์ Lab 05 และ route
`POST /calculate`, `GET /plot.png` ยังคงใช้งานได้เหมือนเดิม ส่วนหน้าเว็บ `/` เปลี่ยนเป็น
**FET Bias & Q-Point Analyzer** ของ Lab 06

## หน่วยที่ใช้ (ทั้งระบบ)

| ปริมาณ | หน่วย |
|---|---|
| กระแส (`I_DSS`, `I_D`, `IDQ`) | **mA** |
| ความต้านทาน (`R_D`, `R_S`, `R_1`, `R_2`, `R_G`) | **kΩ** |
| แรงดัน (`V_P`, `V_GS`, `V_DD`, `V_DS`, `V_G`, `V_S`, `V_D`, `V_T`) | **V** |
| ค่าคงที่ Square-law (`K`) ของ e-MOSFET | **mA/V²** |

`src/fet_analysis.py` ใช้หน่วย mA / kΩ / V ตรง ๆ ทำให้ `ID(mA) × R(kΩ) = V`
ส่วนแกน Lab 05 ยังแปลงเป็น SI (A, Ω) ภายใน `src/units.py` จุดเดียวเหมือนเดิม

## ติดตั้ง

```bash
py -m pip install -r requirements.txt
```

ต้องใช้ Python 3.10 ขึ้นไป (ทดสอบบน 3.15.2) — Flask + matplotlib สำหรับเว็บ/กราฟ
และ Standard Library สำหรับแกนคำนวณ/CLI

> ถ้า `python` ในเครื่องเป็น Microsoft Store alias ให้ใช้ `py` แทนในทุกคำสั่งด้านล่าง

## เริ่มใช้งาน Lab 06 (Web App)

```bash
py app.py
```

เปิดเบราว์เซอร์ที่ <http://127.0.0.1:5000/> แล้ว:

1. เลือก **ชนิด FET** (`JFET`, `d-MOSFET`, `e-MOSFET`) และ **วงจรไบอัส**
   (`Fixed`, `Self`, `Divider`, `Feedback` — เฉพาะปุ่มที่รองรับต่อชนิดอุปกรณ์)
2. ฟิลด์อินพุตจะเปลี่ยนตามชนิด FET/รูปแบบไบอัสโดยอัตโนมัติ
   (เช่น `IDSS`/`VP` สำหรับ JFET/d-MOSFET, `VT`/`K` สำหรับ e-MOSFET)
3. กดปุ่ม **EE01–EE09** ด้านล่างปุ่มคำนวณ เพื่อโหลดค่าและคำนวณกรณีนั้นทันที
   หรือกด **โหลดค่าตัวอย่าง EE0x** ตามชนิด FET/วงจรที่เลือกอยู่ก็ได้
   และยังแก้ค่าช่องกรอกเองได้ตามปกติ หน้าเว็บจะคำนวณใหม่ให้อัตโนมัติ (debounced) และเมื่อกด **คำนวณ / Calculate**
4. ดูผลลัพธ์: badge Operating Status, warnings, ตาราง Inputs / Q-Point / Node Voltages,
   คำอธิบายสมการทีละขั้น, **Schematic SVG** และกราฟ 2 รูปที่อัปเดตตามค่าใหม่

### สรุปกรณี EE01–EE09 (ค่าตัวอย่าง)

| Case | Device / Bias | ค่าอ้างอิง (mA / kΩ / V) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status | ภาพหน้าจอ |
|---|---|---|---|---|---|---|---|
| EE01 | JFET / Fixed | VDD=15, RD=2, VG=−2, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | `model_valid` | [ee01](outputs/lab06/ee01_jfet_fixed.png) |
| EE02 | JFET / Self | VDD=15, RD=2, RS=1, RG=1000, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | `model_valid` | [ee02](outputs/lab06/ee02_jfet_self.png) |
| EE03 | JFET / Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=−4 | 4.127 | −1.127 | 6.746 | `model_valid` | [ee03](outputs/lab06/ee03_jfet_divider.png) |
| EE04 | d-MOSFET / Fixed | VDD=15, RD=0.5, VG=1, IDSS=8, VP=−4 | 12.500 | 1.000 | 8.750 | `model_valid` | [ee04](outputs/lab06/ee04_dmos_fixed.png) |
| EE05 | d-MOSFET / Self | VDD=15, RD=1, RS=1, RG=1000, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | `model_valid` | [ee05](outputs/lab06/ee05_dmos_self.png) |
| EE06 | d-MOSFET / Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=−4 | 11.266 | 0.747 | 7.114 | `model_valid` | [ee06](outputs/lab06/ee06_dmos_divider.png) |
| EE07 | e-MOSFET / Fixed | VDD=15, RD=2, VG=4, VT=2, K=1 | 4.000 | 4.000 | 7.000 | `model_valid` | [ee07](outputs/lab06/ee07_emos_fixed.png) |
| EE08 | e-MOSFET / Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | 2.000 | 4.000 | 10.000 | `model_valid` | [ee08](outputs/lab06/ee08_emos_divider.png) |
| EE09 | e-MOSFET / Feedback | VDD=12, RD=2, RG=1000, VT=2, K=1 | 4.000 | 4.000 | 4.000 | `model_valid` | [ee09](outputs/lab06/ee09_emos_feedback.png) |

### แบบจำลองและสถานะการทำงาน

- **JFET / d-MOSFET (Shockley):** `ID = IDSS (1 − VGS/VP)²` โดย `IDSS > 0`, `VP < 0`
  - JFET: `VGS > 0` → `model_limit` (ไม่รายงาน Q-point)
  - d-MOSFET (depletion-mode): ยอมให้ `VGS > 0` ได้ภายใต้ Shockley (ทำงานใน enhancement region)
  - Cutoff เมื่อ `VGS ≤ VP` → `ID = 0`
- **e-MOSFET (Square-law):** `ID = K (VGS − VT)²` โดย `K > 0` (mA/V²), `VT > 0`
  - Cutoff เมื่อ `VGS ≤ VT` → `ID = 0`
- **Bias relations:**
  - Fixed: `VGS = VG` (Source grounded, `RS = 0`)
  - Self: `VG = 0`, `VGS = −ID RS`
  - Voltage Divider: `VG = VDD R2/(R1+R2)`, `VGS = VG − ID RS`
  - Drain-to-Gate Feedback (e-MOSFET): `VGS = VG = VD = VDD − ID RD` (`IG ≈ 0`, Source grounded)
- **Node voltages:** `VS = ID RS`, `VD = VDD − ID RD`, `VDS = VD − VS`,
  `VGS = VG − VS` (แสดงทุกโหนดพร้อมหน่วย V)
- **Operating Status:** `model_valid`, `cutoff`, `region_fail`, `model_limit`, `no_solution`
  - ตรวจ Saturation ทุกครั้ง: `VDS ≥ VGS − VP` (JFET/d-MOSFET) หรือ `VDS ≥ VGS − VT` (e-MOSFET)
  - `region_fail` แสดงค่าที่แก้ได้พร้อม warning ว่า **ไม่ใช่ Q-point ที่เชื่อถือได้**
  - `model_limit` / `no_solution` ไม่รายงานตัวเลข Q-point (แสดง `—`)
- **กราฟ:** แยก 2 รูปคนละแกน — Transfer Curve + Bias Line (`VGS–ID`) และ
  DC Drain Load Line (`VDS–ID`) จึงไม่นำ Shockley ไปตัดกับ Drain Load Line
- **Schematic:** สัญลักษณ์ JFET (junction gate), d-MOSFET (insulated gate + solid channel)
  และ e-MOSFET (insulated gate + broken channel) ต่างกัน พร้อมค่าอุปกรณ์และโหนดตามวงจรจริง

### Endpoints

| Method | Path | หน้าที่ |
|---|---|---|
| GET | `/` | หน้าเว็บ Lab 06 (device/bias selector, ฟิลด์ dynamic, ผลลัพธ์, schematic, กราฟ 2 รูป) |
| POST | `/api/analyze` | รับ JSON หรือ form-encoded → `{"ok": true, "data": ...}` หรือ HTTP 400 `{"ok": false, "errors": {...}, "message": "..."}` |
| GET | `/plot_transfer.png?...` | PNG กราฟ Transfer Characteristic + Bias Line + Q marker |
| GET | `/plot_loadline.png?...` | PNG กราฟ DC Drain Load Line + Q marker |
| GET | `/schematic.svg?...` | SVG วงจรตาม device/bias/ค่าปัจจุบัน |
| POST | `/calculate` | **Lab 05 (คงเดิม):** รับฟอร์ม Self-Bias JFET → JSON ผลลัพธ์ + `plot_url` |
| GET | `/plot.png?...` | **Lab 05 (คงเดิม):** กราฟ Transfer Curve ของ Lab 05 เป็น PNG |

ตัวอย่าง query ของ endpoint กราฟ/ schematic ใช้ชื่อฟิลด์เดียวกับฟอร์ม:
`device=jfet&bias=self&vdd=15&rd=2&rs=1&rg=1000&idss=8&vp=-4`
หรือ `device=emos&bias=feedback&vdd=12&rd=2&rg=1000&vt=2&k=1`
(หน่วย mA / kΩ / V และ K ใน mA/V²)

### หลักฐาน Lab 06 (ER-06)

รายละเอียดทั้งหมดอยู่ใน [`docs/lab06_validation.md`](docs/lab06_validation.md):

- **Coverage:** ตาราง EE01–EE09 + ภาพหน้าจอจริงทั้ง 9 กรณี
- **Equation Consistency:** 7 ตัวอย่างครอบ JFET / d-MOSFET / e-MOSFET พร้อมการแทนค่าและ physical root
- **Graphical Q-point:** ตรวจ Q marker บน Transfer+Bias และ Drain Load Line (พร้อมภาพกราฟ)
- **Sensitivity:** เปลี่ยน `RS` (EE02) และ `VT` (EE08) แล้วดู ID/VGS/VDS และกราฟเปลี่ยน
- **Model Limits:** `region_fail` (EE02 VDD=6), `cutoff` (EE07 VG=1), `model_limit` (EE01 VG=1),
  validation error รายช่อง
- **คำตอบคำถามการเรียนรู้ 5 ข้อ**

ภาพหน้าจอ/กราฟหลัก:

- [EE02 JFET Self-Bias (หน้าจอเต็ม)](outputs/lab06/ee02_jfet_self.png)
  · [Transfer](outputs/lab06/graphs/ee02_jfet_self_transfer.png)
  · [Load line](outputs/lab06/graphs/ee02_jfet_self_loadline.png)
- [EE04 d-MOSFET Fixed](outputs/lab06/ee04_dmos_fixed.png)
  · [EE07 e-MOSFET Fixed](outputs/lab06/ee07_emos_fixed.png)
  · [EE09 e-MOSFET Feedback](outputs/lab06/ee09_emos_feedback.png)
- [Sensitivity EE02 RS = 2 kΩ](outputs/lab06/sensitivity_ee02_rs_1_to_2.png)
  · [Sensitivity EE08 VT = 3 V](outputs/lab06/sensitivity_ee08_vt_2_to_3.png)
- [Region Fail EE02 VDD = 6 V](outputs/lab06/limit_ee02_region_fail_vdd6.png)
  · [Cutoff EE07 VG = 1 V](outputs/lab06/limit_ee07_cutoff_vg1.png)
  · [Model Limit EE01 VG = 1 V](outputs/lab06/limit_ee01_model_limit_vg1.png)
  · [Validation error](outputs/lab06/validation_empty_vdd.png)

<img src="outputs/lab06/ee02_jfet_self.png" width="720" alt="EE02 JFET Self-Bias หน้าเว็บ Lab 06">

---

## Lab 05 (CLI เดิม — ยังใช้งานได้)

### ใช้งาน CLI

```bash
# Transfer curve + จุดเดียว (J1: VGS = 0)
py -m src.cli --idss 8 --vp -4 --vgs 0

# J3: VGS = -2 V
py -m src.cli --idss 8 --vp -4 --vgs -2

# Self-Bias Q-point (J4)
py -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1

# J5: ลด VDD เหลือ 6 V -> ต้องขึ้น WARNING
py -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1

# ตรวจค่าที่คิดมือเทียบกับ Q-point
py -m src.cli --idss 8 --vp -4 --vgs -2 --vdd 15 --rd 2 --rs 1
```

ตัวเลือกทั้งหมด: `py -m src.cli --help`

| Flag | ความหมาย | หน่วย | ช่วง |
|---|---|---|---|
| `--idss` | I_DSS | mA | > 0 (บังคับ) |
| `--vp` | V_P (pinch-off) | V | < 0 (บังคับ) |
| `--vgs` | จุด V_GS เดียว | V | V_P ≤ V_GS ≤ 0 |
| `--vdd` | V_DD | V | > 0 |
| `--rd` | R_D | kΩ | ≥ 0 |
| `--rs` | R_S | kΩ | > 0 |
| `--plot` | path ของกราฟ | — | ค่าเริ่มต้น `outputs/transfer_curve.png` |
| `--samples` | จำนวนจุดบนกราฟ | จุด | ≥ 2 (ค่าเริ่มต้น 201) |

Self-Bias ต้องให้ `--vdd`, `--rd`, `--rs` ครบทั้งสาม

### ตัวอย่างผลลัพธ์ (J4)

```
=== JFET Transfer Characteristic ===
IDSS = 8.000 mA    VP = -4.000 V    (N-channel JFET, Shockley model)

=== Self-Bias Q-Point ===
VDD = 15.000 V    RD = 2.000 kOhm    RS = 1.000 kOhm
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
Check: VDS >= VGS - VP  ->  9.000 V >= 2.000 V  PASS
สถานะ: Saturation - แบบจำลอง Shockley ใช้ได้

Plot saved: outputs/transfer_curve.png
```

![Transfer curve](outputs/transfer_curve.png)

### ขอบเขตของแบบจำลอง Lab 05 (อ่านก่อนใช้)

- ใช้ได้กับ **N-channel JFET เท่านั้น** และต้องมี **V_P < 0**
- สมการ Shockley `ID = IDSS (1 − VGS/VP)²` ใช้ในช่วง **V_P ≤ V_GS ≤ 0**
- `VGS ≤ VP` → **Cutoff** (ID = 0) ไม่ใช่ error
- `VGS > 0` → **error** (นอกขอบเขตแบบจำลอง) โปรแกรมจะไม่คำนวณต่อ
- Q-point ใช้ได้เมื่อ **VDS ≥ VGS − VP** (Saturation) ถ้าไม่ผ่านโปรแกรมจะพิมพ์ค่าและขึ้น
  `WARNING` ว่า **ตัวเลขนั้นไม่ใช่ Q-point ที่เชื่อถือได้**
- `VDS ≤ 0` → เตือนเพิ่มอีกข้อว่าวงจรจ่ายกระแสที่คำนวณได้ไม่พอ

### หน้าเว็บ Lab 05 (legacy routes)

`POST /calculate` และ `GET /plot.png` ยังทำงานเหมือน Lab 05 ทุกประการ (ทดสอบใน
`tests/test_web.py`) — ใช้ `curl` หรือส่งฟอร์มที่มี `idss`, `vp`, `vdd`, `rd`, `rs`
และ `vgs` (ไม่บังคับ) ได้ตามเดิม

#### ภาพหน้าจอ J1–J6 (Lab 05)

| เคส | สิ่งที่เห็น | ภาพ |
|---|---|---|
| J1 | VGS = 0 → ID = 8.000 mA (Saturation), Q-point 2.000 mA / −2.000 V / 9.000 V | [J1](outputs/screenshots/J1.png) |
| J2 | VGS = −4 V → ID = 0.000 mA (Cutoff) | [J2](outputs/screenshots/J2.png) |
| J3 | VGS = −2 V → ID = 2.000 mA (Saturation) | [J3](outputs/screenshots/J3.png) |
| J4 | Q-point 2.000 mA / −2.000 V / 9.000 V, `9.000 V ≥ 2.000 V PASS` | [J4](outputs/screenshots/J4.png) |
| J5 | VDD = 6 V → `0.000 V ≥ 2.000 V FAIL`, badge ไม่อยู่ใน Saturation + WARNING | [J5](outputs/screenshots/J5.png) |
| J6 | VP = 4 V → ฟอร์มขึ้น error `VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET` (ไม่คำนวณ) | [J6](outputs/screenshots/J6.png) |

---

## โครงสร้างไฟล์

```
jfet-analyzer/
├── app.py                  # Flask: หน้า Lab 06 + API ใหม่ + routes Lab 05 เดิม
├── requirements.txt        # Flask + matplotlib
├── templates/index.html    # UI Lab 06 (device/bias dynamic form, ผลลัพธ์, กราฟ)
├── static/
│   ├── app.js              # fetch /api/analyze + render ตาราง/schematic/กราฟ (vanilla JS)
│   └── style.css
├── src/
│   ├── units.py            # แปลง mA<->A, kOhm<->Ohm (แกน Lab 05)
│   ├── jfet_model.py       # Shockley current + จุดกราฟ Transfer (Lab 05)
│   ├── self_bias.py        # Bisection หา Q-point + ตรวจ Saturation (Lab 05)
│   ├── plot.py             # กราฟ Transfer Lab 05 (Agg backend)
│   ├── cli.py              # argparse + validation + แสดงผล (Lab 05)
│   ├── fet_analysis.py     # Lab 06: 9 bias solvers, validation, status/warnings, explanation
│   ├── fet_plot.py         # Lab 06: Transfer+Bias และ Drain Load Line PNG
│   └── schematic.py        # Lab 06: SVG schematic ต่อ device+bias
├── tests/
│   ├── test_jfet.py        # 44 tests — model/CLI Lab 05
│   ├── test_web.py         # 16 tests — Flask test client (routes Lab 05 + หน้าใหม่)
│   ├── test_fet_analysis.py # 32 tests — EE01–EE09, sensitivity, model limits
│   ├── test_fet_plot.py    # 8 tests — กราฟ/PNG/Q marker/annotation
│   ├── test_schematic.py   # 9 tests — SVG symbols/wiring/escaping
│   └── test_lab6_web.py    # 18 tests — /api/analyze, graph/schematic routes, validation, EE case buttons
├── docs/
│   ├── ideas.md            # Before AI + AI Review (Lab 05)
│   ├── design.md           # Requirements, contract, data flow (Lab 05)
│   ├── validation.md       # J1–J6: Input -> Expected -> Observed -> PASS/FAIL (Lab 05)
│   ├── lab06_design.md     # Lab 06 design, equations, API contract, validation plan
│   ├── lab06_validation.md # Lab 06 ER-06 evidence + คำตอบคำถาม 5 ข้อ
│   └── superpowers/plans/  # แผนดำเนินงาน Lab 06
└── outputs/
    ├── transfer_curve.png
    ├── screenshots/        # J1.png – J6.png (Lab 05)
    └── lab06/              # ภาพหน้าจอ EE01–EE09, sensitivity, model limits
        └── graphs/         # กราฟ PNG + schematic SVG แยกไฟล์
```

## รัน test

```bash
py -m unittest discover -s tests -t . -v
```

ผลที่คาดหวัง: `Ran 127 tests ... OK` (Lab 05 60 + Lab 06 67)

## เอกสารประกอบ

- `docs/ideas.md` — ความคิดก่อนใช้ AI และผลการให้ AI review (Lab 05)
- `docs/design.md` — requirements, input/output contract, data flow, สมการ (Lab 05)
- `docs/validation.md` — ผลตรวจ 6 เคสเทียบกับการคำนวณมือ (Lab 05)
- `docs/lab06_design.md` — สถาปัตยกรรม สมการ API contract และแผนตรวจสอบ Lab 06
- `docs/lab06_validation.md` — หลักฐาน ER-06 ครบ Coverage / Equation Consistency /
  Graphical Q-point / Sensitivity / Model Limits + คำตอบคำถามการเรียนรู้ 5 ข้อ
