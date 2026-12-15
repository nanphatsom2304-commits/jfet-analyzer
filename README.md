# jfet-analyzer

เครื่องมือ Python ขนาดเล็กสำหรับ **N-channel JFET**: วาด Transfer Characteristic ตามแบบจำลอง
Shockley, หา **Q-point ของวงจร Self-Bias** ด้วยวิธี Bisection, ตรวจเงื่อนไข Saturation และ
เตือนเมื่อแบบจำลองใช้ไม่ได้ — ออกแบบมาเพื่อ **ตรวจคำตอบที่คิดด้วยมือ** ในวิชา Electronics

## หน่วยที่ใช้ (ทั้งระบบ)

| ปริมาณ | หน่วย |
|---|---|
| กระแส (I_DSS, I_D) | **mA** |
| ความต้านทาน (R_D, R_S) | **kΩ** |
| แรงดัน (V_P, V_GS, V_DD, V_DS) | **V** |

โปรแกรมแปลงเป็น SI (A, Ω) ภายใน `src/units.py` จุดเดียวเท่านั้น — ไม่มีการผสมหน่วยที่หน้าจอ

## ติดตั้ง

```bash
py -m pip install -r requirements.txt
```

ต้องใช้ Python 3.10 ขึ้นไป (ทดสอบบน 3.15.2) — แกนคำนวณ/CLI ใช้ Standard Library + matplotlib
ส่วนหน้าเว็บ (ไม่บังคับ) ใช้ Flask (`app.py`)

> ถ้า `python` ในเครื่องเป็น Microsoft Store alias ให้ใช้ `py` แทนในทุกคำสั่งด้านล่าง

## ใช้งาน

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

## ตัวอย่างผลลัพธ์ (J4)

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

## ขอบเขตของแบบจำลอง (อ่านก่อนใช้)

- ใช้ได้กับ **N-channel JFET เท่านั้น** และต้องมี **V_P < 0**
- สมการ Shockley `I_D = I_DSS (1 − V_GS/V_P)²` ใช้ในช่วง **V_P ≤ V_GS ≤ 0**
- `V_GS ≤ V_P` → **Cutoff** (I_D = 0) ไม่ใช่ error
- `V_GS > 0` → **error** (นอกขอบเขตแบบจำลอง) โปรแกรมจะไม่คำนวณต่อ
- Q-point ใช้ได้เมื่อ **V_DS ≥ V_GS − V_P** (Saturation) ถ้าไม่ผ่านโปรแกรมจะพิมพ์ค่าและขึ้น
  `WARNING` ว่า **ตัวเลขนั้นไม่ใช่ Q-point ที่เชื่อถือได้**
- `V_DS ≤ 0` → เตือนเพิ่มอีกข้อว่าวงจรจ่ายกระแสที่คำนวณได้ไม่พอ

## หน้าเว็บ (Web UI)

หน้าเว็บ Flask สำหรับกรอกค่า **IDSS, VP, VGS, VDD, RD, RS** แล้วแสดงผล Input/Output
ตาราง Transfer Point, Q-point, Saturation check, Warning และ **กราฟ Transfer Curve**
(วาดฝั่งเซิร์ฟเวอร์ด้วย matplotlib ตัวเดียวกับ CLI — ไม่มี CDN ใช้งานออฟไลน์ได้)

```bash
py app.py
```

แล้วเปิดเบราว์เซอร์ที่ `http://127.0.0.1:5000/` กรอกค่าแล้วกด **คำนวณ / Calculate**

| Method | Path | หน้าที่ |
|---|---|---|
| GET | `/` | หน้าเว็บ (ฟอร์ม + ผลลัพธ์ + กราฟ) |
| POST | `/calculate` | รับฟอร์ม (mA / kΩ / V) → JSON ผลลัพธ์ + `warnings` + `plot_url` |
| GET | `/plot.png?idss=8&vp=-4&vgs=-2&vdd=15&rd=2&rs=1` | กราฟ Transfer Curve เป็น PNG (จุด Q + จุด VGS ที่ตรวจ) |

- validation เดียวกับ CLI (`src/`): หน่วย mA / kΩ / V, V_P < 0, V_GS > 0 ถูกปฏิเสธ,
ค่าล้นตอนแปลงหน่วยถูกจับก่อนคำนวณ, J5 ได้ `WARNING` (ไม่ false success)
ส่วนนี้เป็น presentation layer เพิ่มเติมหลังส่ง CLI — ไม่เปลี่ยน contract ของแกนคำนวณ

### ภาพหน้าจอ J1–J6 (รันจากหน้าเว็บ)

| เคส | สิ่งที่เห็นบนหน้าเว็บ | ภาพ |
|---|---|---|
| J1 | VGS = 0 → ID = 8.000 mA (Saturation), Q-point 2.000 mA / −2.000 V / 9.000 V | [J1](outputs/screenshots/J1.png) |
| J2 | VGS = −4 V → ID = 0.000 mA (Cutoff) | [J2](outputs/screenshots/J2.png) |
| J3 | VGS = −2 V → ID = 2.000 mA (Saturation) | [J3](outputs/screenshots/J3.png) |
| J4 | Q-point 2.000 mA / −2.000 V / 9.000 V, `9.000 V ≥ 2.000 V PASS` | [J4](outputs/screenshots/J4.png) |
| J5 | VDD = 6 V → `0.000 V ≥ 2.000 V FAIL`, badge ไม่อยู่ใน Saturation + WARNING | [J5](outputs/screenshots/J5.png) |
| J6 | VP = 4 V → ฟอร์มขึ้น error `VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET` (ไม่คำนวณ) | [J6](outputs/screenshots/J6.png) |

## โครงสร้างไฟล์

```
jfet-analyzer/
├── app.py              # Flask Web UI (presentation layer)
├── requirements.txt    # Flask + matplotlib
├── templates/index.html
├── static/
│   ├── app.js          # fetch /calculate + แสดงตาราง/กราฟ (vanilla JS)
│   └── style.css
├── src/
│   ├── units.py        # แปลง mA<->A, kOhm<->Ohm + จัดรูปแบบตัวเลข
│   ├── jfet_model.py   # Shockley current + จุดกราฟ Transfer
│   ├── self_bias.py    # Bisection หา Q-point + ตรวจ Saturation
│   ├── plot.py         # วาดกราฟเป็น PNG (Agg backend) + คืน PNG bytes
│   └── cli.py          # argparse + validation + แสดงผล
├── tests/
│   ├── test_jfet.py    # 44 tests (unittest) — model/CLI
│   └── test_web.py     # 16 tests (unittest) — Flask test client
├── docs/
│   ├── ideas.md        # Before AI + AI Review
│   ├── design.md       # Requirements, contract, data flow
│   └── validation.md   # J1–J6: Input -> Expected -> Observed -> PASS/FAIL
└── outputs/
    ├── transfer_curve.png
    └── screenshots/    # J1.png – J6.png (หน้าเว็บ)
```

## รัน test

```bash
py -m unittest discover -s tests -t . -v
```

ผลที่คาดหวัง: `Ran 60 tests ... OK` (model/CLI 44 + Web UI 16)

## เอกสารประกอบ

- `docs/ideas.md` — ความคิดก่อนใช้ AI และผลการให้ AI review
- `docs/design.md` — requirements, input/output contract, data flow diagram, สมการที่ใช้
- `docs/validation.md` — ผลตรวจ 6 เคสเทียบกับการคำนวณมือ
