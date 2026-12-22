# Lab 06 Validation — FET Bias & Q-Point Analyzer

> หลักฐานเชิงวิศวกรรมสำหรับ EE01–EE09: Coverage · Equation Consistency · Graphical Q-point · Sensitivity · Model Limits

- **Repo:** `jfet-analyzer` (ต่อยอดจาก Lab 05)
- **รันหน้าเว็บ:** `py app.py` แล้วเปิด `http://127.0.0.1:5000/`
- **ชุดทดสอบอัตโนมัติ:** `py -m unittest discover -s tests -t . -v`
- **ผลทดสอบล่าสุด:** `Ran 126 tests ... OK` (Lab 05 60 + Lab 06 66)
- **สภาพแวดล้อม:** Windows, Python 3.15.2, Flask + matplotlib, UI เป็น vanilla JS (ไม่มี CDN)

หน้าจอที่บันทึกไว้ด้านล่างเป็นภาพจากหน้าเว็บจริงหลังปรับค่าในฟอร์ม
ไฟล์ภาพอยู่ใน [`outputs/lab06/`](../outputs/lab06/) และกราฟ/ schematic แยกไฟล์อยู่ใน
[`outputs/lab06/graphs/`](../outputs/lab06/graphs/)

---

## 1. Coverage — EE01–EE09

ทุกกรณีใช้หน่วย **mA / kΩ / V** และ e-MOSFET ใช้ **K ใน mA/V²** ค่าด้านล่างอ่านจากหน้าเว็บ
(ตาราง Inputs, Q-Point, Node Voltages) โดยตรง และตรงกับ unit tests ใน
`tests/test_fet_analysis.py`

| Case | Device / Bias | ค่าที่ป้อน | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG / VS / VD (V) | Status | หลักฐาน |
|---|---|---|---|---|---|---|---|---|
| **EE01** | JFET / Fixed | VDD=15, RD=2, VG=−2, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | −2.000 / 0.000 / 11.000 | `model_valid` | [ภาพ](../outputs/lab06/ee01_jfet_fixed.png) |
| **EE02** | JFET / Self | VDD=15, RD=2, RS=1, RG=1000, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | 0.000 / 2.000 / 11.000 | `model_valid` | [ภาพ](../outputs/lab06/ee02_jfet_self.png) |
| **EE03** | JFET / Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=−4 | 4.127 | −1.127 | 6.746 | 3.000 / 4.127 / 10.873 | `model_valid` | [ภาพ](../outputs/lab06/ee03_jfet_divider.png) |
| **EE04** | d-MOSFET / Fixed | VDD=15, RD=0.5, VG=+1, IDSS=8, VP=−4 | 12.500 | +1.000 | 8.750 | 1.000 / 0.000 / 8.750 | `model_valid` | [ภาพ](../outputs/lab06/ee04_dmos_fixed.png) |
| **EE05** | d-MOSFET / Self | VDD=15, RD=1, RS=1, RG=1000, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | 0.000 / 2.000 / 13.000 | `model_valid` | [ภาพ](../outputs/lab06/ee05_dmos_self.png) |
| **EE06** | d-MOSFET / Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=−4 | 11.266 | +0.747 | 7.114 | 3.000 / 2.253 / 9.367 | `model_valid` | [ภาพ](../outputs/lab06/ee06_dmos_divider.png) |
| **EE07** | e-MOSFET / Fixed | VDD=15, RD=2, VG=+4, VT=2, K=1 | 4.000 | +4.000 | 7.000 | 4.000 / 0.000 / 7.000 | `model_valid` | [ภาพ](../outputs/lab06/ee07_emos_fixed.png) |
| **EE08** | e-MOSFET / Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | 2.000 | +4.000 | 10.000 | 5.000 / 1.000 / 11.000 | `model_valid` | [ภาพ](../outputs/lab06/ee08_emos_divider.png) |
| **EE09** | e-MOSFET / Feedback | VDD=12, RD=2, RG=1000, VT=2, K=1 | 4.000 | +4.000 | 4.000 | 4.000 / 0.000 / 4.000 | `model_valid` | [ภาพ](../outputs/lab06/ee09_emos_feedback.png) |

**สิ่งที่ตรวจได้จาก Coverage:**

- ทั้ง 9 กรณีแสดง `VG`, `VS`, `VD`, `VGS = VG − VS`, `VDS = VD − VS` สอดคล้องกันเสมอ
  (`VGS = VG − VS` และ `VDS = VD − VS` ตรงทุกกรณี)
- ทุกกรณี `model_valid` ผ่าน Saturation check:
  `VDS ≥ VGS − VP` (JFET/d-MOSFET) หรือ `VDS ≥ VGS − VT` (e-MOSFET) และไม่มี warning
- EE04 เป็น d-MOSFET ที่ `VGS = +1 V > 0` ยังใช้ Shockley ได้ เพราะ d-MOSFET เป็น depletion-mode
- EE03 แสดงชัดว่า `VG = 3.000 V` จาก divider **ไม่เท่ากับ** `VGSQ = −1.127 V`
  เพราะมี `VS = 4.127 V` จาก `ID × RS`
- EE09 มี `VG = VD = 4.000 V` ตรงตามเงื่อนไข feedback (`IG ≈ 0`, `VG = VD`)

---

## 2. Equation Consistency — อย่างน้อย 3 ตัวอย่าง ครบทั้ง 3 ตระกูล

### 2.1 EE02 — JFET Self-Bias (Shockley)

พารามิเตอร์: `IDSS = 8 mA`, `VP = −4 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `VDD = 15 V`

```
Device model (Shockley):  ID = IDSS (1 − VGS/VP)² = 8 (1 − VGS/(−4))²
Bias relation (Self):     VG = 0 V,  VGS = −ID × RS = −ID × 1 kΩ
รวมสมการ:                ID = 0.5 ID² − 5 ID + 8 = 0
ราก:                      ID = 2 mA หรือ 8 mA
                         ID = 8 mA → VGS = −8 V < VP (−4 V) → ทิ้ง
                         ID = 2 mA → VGS = −2 V อยู่ในช่วง VP..0 → ใช้
VDSQ = VDD − IDQ(RD + RS) = 15 − 2(2 + 1) = 9.000 V
VG = 0 V, VS = IDQ RS = 2.000 V, VD = VDD − IDQ RD = 11.000 V
Saturation: VDS = 9.000 V ≥ VGS − VP = −2 − (−4) = 2.000 V → PASS
```

**เทียบกับหน้าเว็บ:** IDQ = 2.000 mA, VGSQ = −2.000 V, VDSQ = 9.000 V,
VG/VS/VD = 0.000 / 2.000 / 11.000 V — ตรงกับการคำนวณมือ

### 2.2 EE03 — JFET Voltage-Divider Bias (Shockley + เลือกรากฟิสิกส์)

พารามิเตอร์: `VDD = 15 V`, `RD = 1 kΩ`, `RS = 1 kΩ`, `R1 = 400 kΩ`, `R2 = 100 kΩ`,
`IDSS = 8 mA`, `VP = −4 V`

```
VG = VDD × R2/(R1 + R2) = 15 × 100/(400 + 100) = 3.000 V
VGS = VG − ID RS = 3 − ID
ID = 8 (1 − (3 − ID)/(−4))² = 8 (1 + (3 − ID)/4)²
   = 8 (1.75 − 0.25 ID)² = 0.5 (7 − ID)²
0.5 ID² − 8 ID + 24.5 = 0  →  ID² − 16 ID + 49 = 0
ID = 8 ± √15 = 11.873 mA หรือ 4.127 mA
     ID = 11.873 → VGS = 3 − 11.873 = −8.873 V < VP (−4 V) → ทิ้ง
     ID = 4.127  → VGS = 3 − 4.127 = −1.127 V อยู่ในช่วง VP..0 → ใช้
VGSQ = 3.000 − 4.127 = −1.127 V
VDSQ = 15 − 4.127 × (1 + 1) = 6.746 V
VG = 3.000 V, VS = 4.127 V, VD = 15 − 4.127 × 1 = 10.873 V
Saturation: VDS = 6.746 V ≥ VGS − VP = −1.127 − (−4) = 2.873 V → PASS
```

**ข้อสังเกต:** `VG = 3.000 V` ไม่ใช่ `VGSQ`; ต้องหัก `VS = ID RS` ก่อน และเลือก physical root
(4.127 mA) ไม่ใช่ราก 11.873 mA ที่หลุดขอบเขต Shockley

### 2.3 EE04 — d-MOSFET Fixed Bias (Shockley, VGS บวก)

พารามิเตอร์: `VDD = 15 V`, `RD = 0.5 kΩ`, `VG = +1 V`, `IDSS = 8 mA`, `VP = −4 V`

```
Fixed bias: VGS = VG = +1.000 V (Source grounded, RS = 0)
ID = 8 (1 − 1/(−4))² = 8 (1 + 0.25)² = 8 × 1.5625 = 12.500 mA
VDS = VDD − ID RD = 15 − 12.500 × 0.5 = 8.750 V
VG = 1.000 V, VS = 0.000 V, VD = 8.750 V
Saturation: VDS = 8.750 V ≥ VGS − VP = 1 − (−4) = 5.000 V → PASS
```

d-MOSFET ยอมให้ `VGS > 0` ได้ใต้แบบจำลอง Shockley (enhancement mode) ค่า 12.500 mA
จึงไม่ถูก reject เหมือน JFET

### 2.4 EE06 — d-MOSFET Voltage-Divider Bias

พารามิเตอร์: `VDD = 15 V`, `RD = 0.5 kΩ`, `RS = 0.2 kΩ`, `R1 = 400 kΩ`, `R2 = 100 kΩ`,
`IDSS = 8 mA`, `VP = −4 V`

```
VG = 15 × 100/(400 + 100) = 3.000 V
VGS = 3.000 − 0.2 ID
ID = 8 (1 − VGS/(−4))²  →  ID = 15 − 5(−9 + √95) = 11.266 mA
VGSQ = −9 + √95 = +0.747 V
VDSQ = 15 − 11.266 × (0.5 + 0.2) = 7.114 V
VG = 3.000 V, VS = 11.266 × 0.2 = 2.253 V, VD = 15 − 11.266 × 0.5 = 9.367 V
Saturation: VDS = 7.114 V ≥ VGS − VP = 0.747 + 4 = 4.747 V → PASS
```

### 2.5 EE07 — e-MOSFET Fixed Bias (Square-law + Threshold)

พารามิเตอร์: `VDD = 15 V`, `RD = 2 kΩ`, `VG = +4 V`, `VT = 2 V`, `K = 1 mA/V²`

```
Fixed bias (Source grounded): VGS = VG = 4.000 V
Square-law: ID = K (VGS − VT)² = 1 × (4 − 2)² = 4.000 mA
VDS = 15 − 4.000 × 2 = 7.000 V
VG = 4.000 V, VS = 0.000 V, VD = 7.000 V
Saturation: VDS = 7.000 V ≥ VGS − VT = 4 − 2 = 2.000 V → PASS
```

ที่นี่ใช้ **Square-law** ไม่ใช่ Shockley และต้องมี `VGS > VT` (4 V > 2 V) จึงนำกระแส

### 2.6 EE08 — e-MOSFET Voltage-Divider Bias

```
VG = 15 × 100/(200 + 100) = 5.000 V
VGS = 5 − 0.5 ID
ID = 0.5 (VGS − 2)² = 0.5 (3 − 0.5 ID)²
รากฟิสิกส์: IDQ = 2.000 mA → VGSQ = 5 − 0.5(2) = 4.000 V (> VT = 2 V)
VDSQ = 15 − 2.000 × (2 + 0.5) = 10.000 V
VS = 2.000 × 0.5 = 1.000 V, VD = 15 − 2.000 × 2 = 11.000 V
Saturation: VDS = 10.000 V ≥ VGS − VT = 4 − 2 = 2.000 V → PASS
```

### 2.7 EE09 — e-MOSFET Drain-to-Gate Feedback Bias

พารามิเตอร์: `VDD = 12 V`, `RD = 2 kΩ`, `RG = 1000 kΩ`, `VT = 2 V`, `K = 1 mA/V²`

```
IG ≈ 0 → ไม่มีแรงดันตกคร่อม RG: VG = VD
Source grounded: VGS = VG = VD = VDD − ID RD = 12 − 2 ID
Square-law: ID = (VGS − VT)² = (10 − 2 ID)²
4 ID² − 41 ID + 100 = 0  →  ID = (41 ± 9)/8 = 6.25 mA หรือ 4.00 mA
     ID = 6.25 → VGS = 12 − 12.5 = −0.5 V < VT (2 V) → ทิ้ง
     ID = 4.00 → VGS = 12 − 8 = 4.000 V > VT → ใช้
VDSQ = VDD − IDQ(RD + RS) = 12 − 4 × (2 + 0) = 4.000 V
VG = VD = 4.000 V, VS = 0.000 V
Saturation: VDS = 4.000 V ≥ VGS − VT = 4 − 2 = 2.000 V → PASS
```

**สรุป Equation Consistency:** ทั้ง 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) และทั้ง 4 รูปแบบ
ไบอัส (Fixed, Self, Divider, Feedback) ให้ค่าตรงกับสมการที่แทนมือ และมี physical-root
filter บันทึกไว้ใน `src/fet_analysis.py` + tests `tests/test_fet_analysis.py`

---

## 3. Graphical Q-point

หน้าเว็บวาดกราฟ 2 รูปแยกกัน โดยใช้ผล `analyze()` ชุดเดียวกับตาราง:

1. **Transfer Characteristic + Bias Line** บนแกน `VGS (V)` – `ID (mA)`
   - เส้นอุปกรณ์เป็น **Shockley curve** (JFET/d-MOSFET) หรือ **Square-law curve** (e-MOSFET)
   - เส้น Bias Line วาดจากสมการไบอัสของวงจรนั้น
   - จุดตัดคือ **Q-point** ซึ่งมีพิกัด `(VGSQ, IDQ)` ตรงกับตาราง
2. **DC Drain Load Line** บนแกน `VDS (V)` – `ID (mA)`
   - เส้นโหลด `ID = (VDD − VDS)/(RD + RS)` ผ่าน `(0, VDD/(RD+RS))` และ `(VDD, 0)`
   - จุด Q อยู่บนเส้นโหลดที่ `(VDSQ, IDQ)`

> Important: ไม่ได้นำเส้น Shockley ไปวาดตัดกับ Drain Load Line เพราะเป็นคนละแกน
> (VGS–ID vs VDS–ID) — กราฟทั้งสองจึงแยกกันและใช้ Q-point เดียวกันเป็นตัวเชื่อม

**ตัวอย่างตรวจด้วยตาและตัวเลข:**

- **EE02:** Bias line `VGS = −ID × 1 kΩ` ตัด Shockley ที่ `(−2.000 V, 2.000 mA)` →
  ตรงกับ Q marker บนกราฟ Transfer; Drain Load Line ผ่าน `(0, 5 mA)` และ `(15 V, 0)`
  และ Q marker อยู่ที่ `(9.000 V, 2.000 mA)` (ตรวจ: `9 + 3×2 = 15 V`)
  <img src="../outputs/lab06/graphs/ee02_jfet_self_transfer.png" width="420" alt="EE02 transfer graph">
  <img src="../outputs/lab06/graphs/ee02_jfet_self_loadline.png" width="420" alt="EE02 load line">

- **EE03:** Bias line จาก `VG = 3 V, RS = 1 kΩ` ตัด Shockley ที่ `(−1.127 V, 4.127 mA)`;
  Load Line ผ่าน `(0, 7.5 mA)` และ `(15 V, 0)` และ Q อยู่ที่ `(6.746 V, 4.127 mA)`
  (ตรวจ: `6.746 + 2×4.127 ≈ 15 V`)
  <img src="../outputs/lab06/graphs/ee03_jfet_divider_transfer.png" width="420" alt="EE03 transfer graph">
  <img src="../outputs/lab06/graphs/ee03_jfet_divider_loadline.png" width="420" alt="EE03 load line">

- **EE04:** Bias line `VGS = 1 V` ตัด Shockley ที่ `(1.000 V, 12.500 mA)`;
  Load Line ผ่าน `(0, 30 mA)` และ `(15 V, 0)` และ Q อยู่ที่ `(8.750 V, 12.500 mA)`
  (ตรวจ: `8.75 + 0.5×12.5 = 15 V`)
  <img src="../outputs/lab06/graphs/ee04_dmos_fixed_transfer.png" width="420" alt="EE04 transfer graph">
  <img src="../outputs/lab06/graphs/ee04_dmos_fixed_loadline.png" width="420" alt="EE04 load line">

- **EE07:** Square-law ตัด Bias line `VGS = 4 V` ที่ `(4.000 V, 4.000 mA)`;
  Load Line ผ่าน `(0, 7.5 mA)` และ `(15 V, 0)` และ Q อยู่ที่ `(7.000 V, 4.000 mA)`
  (ตรวจ: `7 + 2×4 = 15 V`)
  <img src="../outputs/lab06/graphs/ee07_emos_fixed_transfer.png" width="420" alt="EE07 transfer graph">
  <img src="../outputs/lab06/graphs/ee07_emos_fixed_loadline.png" width="420" alt="EE07 load line">

- **EE09:** Square-law ตัด Feedback line `VGS = 12 − 2 ID` ที่ `(4.000 V, 4.000 mA)`;
  Load Line ผ่าน `(0, 6 mA)` และ `(12 V, 0)` และ Q อยู่ที่ `(4.000 V, 4.000 mA)`
  (ตรวจ: `4 + 2×4 = 12 V`)
  <img src="../outputs/lab06/graphs/ee09_emos_feedback_transfer.png" width="420" alt="EE09 transfer graph">
  <img src="../outputs/lab06/graphs/ee09_emos_feedback_loadline.png" width="420" alt="EE09 load line">

ภาพหน้าจอเต็มของทั้ง 9 กรณี (ฟอร์ม + ตาราง + schematic + คำอธิบาย + กราฟ 2 รูป)
อยู่ในตาราง Coverage ด้านบน และ `tests/test_fet_plot.py` ตรวจว่ามี curve/bias line/load line/Q
marker/annotation ตามสถานะทุกกรณี

---

## 4. Sensitivity — เปลี่ยนค่าแล้ว Q และกราฟเปลี่ยนอย่างไร

ทดสอบบนหน้าเว็บจริง (auto-update หลังแก้ค่า) และยืนยันด้วย unit tests:

| การทดลอง | ค่าเดิม | ค่าใหม่ | ผลที่สังเกต | คำอธิบายทางอิเล็กทรอนิกส์ |
|---|---|---|---|---|
| **EE02 เพิ่ม RS** | RS = 1 kΩ → IDQ = 2.000 mA, VGSQ = −2.000 V, VDSQ = 9.000 V | RS = 2 kΩ → IDQ = **1.219 mA**, VGSQ = **−2.438 V**, VDSQ = **10.123 V** | ID ลด, VGS ลบมากขึ้น, VDS เพิ่ม; จุดตัดบนกราฟเลื่อนลงซ้าย | สมการ `VGS = −ID RS` เขียนเป็น `ID = −VGS/RS` บนกราฟ VGS–ID ทำให้ความชัน `−1/RS` มีขนาดเล็กลง (เส้น Bias แบนลง) เมื่อ RS มากขึ้น จุดตัดกับ Shockley จึงไปที่ ID ต่ำลงและ VGS ลบขึ้น; `VS = ID RS = 2.438 V` และ Q เสถียรขึ้นจาก negative feedback ของ RS |
| **EE08 เพิ่ม VT** | VT = 2 V → IDQ = 2.000 mA, VGSQ = 4.000 V, VDSQ = 10.000 V | VT = 3 V → IDQ = **1.072 mA**, VGSQ = **4.464 V**, VDSQ = **12.321 V** | ID ลด, VDS เพิ่ม; VGS เพิ่มเล็กน้อย; กราฟ Square-law เลื่อนขวา | e-MOSFET ต้องมี `VGS − VT` พอจะนำกระแส เมื่อ VT สูงขึ้น overdrive `(VGS − VT)` ลดลงที่ VGS ใด ๆ เส้น Square-law จึงเลื่อนขวา/ลง จุดตัดกับ Bias Line ไปที่ ID ต่ำลง; เมื่อ ID ลดลง VS = ID RS ลดลง (0.536 V) จึงทำให้ VGS = VG − VS สูงขึ้น |
| **EE07 ลด VG** | VG = 4 V → IDQ = 4.000 mA (`model_valid`) | VG = 1 V → IDQ = **0.000 mA** (`cutoff`) | กระแสเป็นศูนย์, VDS = VDD = 15 V | ลด Gate voltage ต่ำกว่า VT = 2 V ทำให้ `VGS ≤ VT` จึงไม่มี channel (Cutoff) ไม่ใช่ Q-point ที่นำกระแส |

ภาพหลักฐาน:

- [sensitivity_ee02_rs_1_to_2.png](../outputs/lab06/sensitivity_ee02_rs_1_to_2.png)
  (RS = 2 kΩ → ID 1.219 mA / VGS −2.438 V / VDS 10.123 V)
- [sensitivity_ee08_vt_2_to_3.png](../outputs/lab06/sensitivity_ee08_vt_2_to_3.png)
  (VT = 3 V → ID 1.072 mA / VGS 4.464 V / VDS 12.321 V)
- [limit_ee07_cutoff_vg1.png](../outputs/lab06/limit_ee07_cutoff_vg1.png)
  (VG = 1 V < VT → Cutoff)

กราฟในหน้าจอทั้งสองภาพเปลี่ยนตามค่าจริง: Bias line/เส้น Square-law เลื่อน และ Q marker
ย้ายไปยังจุดใหม่ ไม่ได้ค้างค่าเดิม

---

## 5. Model Limits — Cutoff / Region Fail / Model Limit

ระบบตรวจ Operating Region ทุกครั้งก่อนรายงาน `model_valid` (ER-02) และไม่รายงานตัวเลข
เป็น Q-point ที่เชื่อถือได้เมื่ออยู่นอกขอบเขต

| การทดสอบ | ค่าที่เปลี่ยน | สถานะที่รายงาน | ตัวเลข/ข้อความที่เห็น | ทำไมต้องเตือน |
|---|---|---|---|---|
| **EE02 ลด VDD** | VDD = 15 → **6 V** | `region_fail` (badge “ผลยังไม่รับรอง (Warning)”) | IDQ = 2.000 mA, VGSQ = −2.000 V, VDSQ = **0.000 V**; `VDS = 0.000 V < VGS − VP = 2.000 V → FAIL`; warning: “ไม่อยู่ใน Saturation … ตัวเลขนี้ไม่ใช่ Q-point ที่เชื่อถือได้” | สมการ Shockley/Self-Bias แก้ได้ทางคณิตศาสตร์ แต่ `VDS = 0 V` ไม่พอให้ JFET อยู่ใน Saturation (ต้อง ≥ 2 V) แบบจำลอง Shockley ที่ใช้จึงไม่ครอบคลุมจุดนี้ |
| **EE07 ลด VG** | VG = 4 → **1 V** (< VT = 2 V) | `cutoff` | IDQ = **0.000 mA**, VGSQ = 1.000 V, VDSQ = 15.000 V; warning: `VGS = 1.000 V ≤ VT = 2.000 V → ID = 0 mA` | e-MOSFET เป็น enhancement-mode ต้องมี `VGS > VT`; ที่ VG = 1 V ไม่มี channel จึงไม่มีกระแส ไม่สามารถใช้ Square-law ใน active ได้ |
| **EE01 เพิ่ม VG เป็นบวก** | VG = −2 → **+1 V** (JFET) | `model_limit` | IDQ = **— (ไม่รายงาน Q-point)**, VGSQ = —, VDSQ = —; warning: `VGS > 0 V: JFET N-channel ใช้แบบจำลอง Shockley ได้เฉพาะ VP < VGS <= 0 เท่านั้น` | Shockley ของ N-JFET กำหนด `V_P < V_GS ≤ 0`; การให้ VGS > 0 อยู่นอกแบบจำลอง (junction อาจ forward bias) จึงไม่คำนวณ Q-point |
| **Validation อินพุต** | ลบ VDD ว่าง / device+bias ไม่เข้ากัน / VP = +4 | HTTP 400 (ไม่ใช่ภาพ/Q-point) | error รายช่อง เช่น `กรุณากรอกค่านี้` / `bias` / `VP ต้องน้อยกว่า 0 V` | ค่าอินพุตไม่ถูกต้องต้องหยุดก่อนคำนวณ ไม่ปล่อยให้ UI แสดง Q-point ปลอม |

ภาพหลักฐาน:

- [limit_ee02_region_fail_vdd6.png](../outputs/lab06/limit_ee02_region_fail_vdd6.png)
  — badge Region Fail + warning + กราฟมี annotation “Region fail: VDS < saturation limit”
- [limit_ee07_cutoff_vg1.png](../outputs/lab06/limit_ee07_cutoff_vg1.png)
  — badge Cutoff + warning + Q marker อยู่ที่ `ID = 0` บนกราฟ
- [limit_ee01_model_limit_vg1.png](../outputs/lab06/limit_ee01_model_limit_vg1.png)
  — badge Model Limit + ไม่มี Q marker บนกราฟ (`No Q-point`)
- [validation_empty_vdd.png](../outputs/lab06/validation_empty_vdd.png)
  — ฟิลด์ VDD ขึ้น error รายช่องและไม่แสดงผลลัพธ์

**สรุป ER-02:** กรณี `region_fail` ยังแสดงตัวเลขที่แก้ได้ทางพีชคณิต แต่ติด warning ชัดเจนว่า
**ไม่ใช่ Q-point ที่เชื่อถือได้**; กรณี `model_limit`/`no_solution` ไม่รายงาน IDQ/VGSQ/VDSQ
เป็นตัวเลข Q-point (แสดง —) และไม่ประกาศ `model_valid`

---

## 6. คำตอบคำถามสรุปการเรียนรู้ 5 ข้อ

### 6.1 จุดตัด Transfer Characteristic กับ Bias Line ให้ผลทางวิศวกรรมอะไร?

จุดตัดคือคำตอบร่วมของ **สมการอุปกรณ์** (Shockley หรือ Square-law: กระแสที่ FET ยอมให้ไหล
ที่ VGS หนึ่ง) กับ **สมการไบอัส** (ความสัมพันธ์ VGS–ID ที่วงจรภายนอกบังคับ) จึงได้
**DC quiescent operating point** `(IDQ, VGSQ)` ของวงจรจริง ใช้หาวงจรทำงานที่กระแสเท่าไร
มี overdrive (`VGS − VP` หรือ `VGS − VT`) เท่าไร และเมื่อรวมกับ `VDSQ` ทำให้ตรวจได้ว่าอยู่ใน
Saturation หรือไม่ — ถ้าไม่ตัดกันในช่วงที่แบบจำลองใช้ได้หรือไม่ผ่าน region check
ก็ไม่ควรถือว่าเป็น Q-point ที่เชื่อถือได้

### 6.2 เหตุใด e-MOSFET ต้องพิจารณา VT และวงจร Gate Bias ต่างจาก JFET?

e-MOSFET เป็น **enhancement-mode** (ปกติไม่นำกระแส) ต้องมี `VGS > VT > 0` เพื่อสร้าง
inversion channel และกระแสเป็น `ID = K(VGS − VT)²` (Square-law) จึงต้องออกแบบ Gate Bias
ให้ยก VGS ขึ้นเหนือ VT เช่น Fixed Bias ด้วย VG > VT, Voltage-Divider ที่ให้ VG สูงพอ หรือ
Drain-to-Gate Feedback ที่ `VG = VD = VDD − ID RD` ส่วน JFET/d-MOSFET ใช้ Shockley
`ID = IDSS(1 − VGS/VP)²`: JFET ทำงานได้ที่ `VP ≤ VGS ≤ 0` ส่วน d-MOSFET ซึ่งเป็น
depletion-mode ยังรองรับ `VGS > 0` ได้ภายใต้แบบจำลอง จึงใช้ Self-Bias (`VG = 0,
VGS = −ID RS`) หรือ Fixed Bias ด้วย VG ลบ/ศูนย์ได้; e-MOSFET จะใช้ Self-Bias แบบ
Source grounded ไม่ได้เพราะ VGS จะไม่เป็นบวก

### 6.3 การเปลี่ยน RS ส่งผลต่อเส้น Bias และ Q อย่างไร?

ใน Self-Bias/Divider Bias สมการไบอัสคือ `VGS = VG − ID RS` (Self: VG = 0) หรือ
`ID = (VG − VGS)/RS` บนกราฟ VGS–ID เมื่อเพิ่ม RS ความชัน `−1/RS` มีขนาดเล็กลง
เส้น Bias จะ **แบนลง** (ที่ ID เดียวกันต้องใช้ |VGS| มากขึ้น) จุดตัดกับ Shockley/Square-law
จึงเลื่อนไปที่ **ID ต่ำลง** และสำหรับ Self-Bias ของ JFET/d-MOSFET จะได้ **VGS ลบมากขึ้น**
พร้อมกับ `VS = ID RS` และ `VDS = VDD − ID(RD+RS)` ที่เปลี่ยนตาม
ตัวอย่าง EE02: RS 1 → 2 kΩ ทำให้ ID 2.000 → 1.219 mA, VGS −2.000 → −2.438 V,
VDS 9.000 → 10.123 V (และ VS 2.000 → 2.438 V) RS จึงเป็นทั้งตัวกำหนด Q และเป็น
negative feedback ที่ช่วยให้ Q เสถียรขึ้นเมื่อ FET มีการกระจายตัว

### 6.4 Feedback Bias และ Self-Bias ต่างกันอย่างไรในการกำหนด VGS?

- **Self-Bias:** Gate ต่อ GND ผ่าน RG → `VG = 0`, Source ผ่าน RS → `VS = ID RS`
  ดังนั้น `VGS = VG − VS = −ID RS` เป็นแรงดันลบที่เกิดจากกระแสที่ไหลผ่าน RS ไปยัง Source
  จึงเหมาะกับ JFET/d-MOSFET (depletion-mode) และมี negative feedback จาก RS
- **Drain-to-Gate Feedback Bias:** Source grounded, Gate ต่อกับ Drain ผ่าน RG โดย
  `IG ≈ 0` ทำให้ไม่มีแรงดันตกคร่อม RG → `VG = VD = VDD − ID RD` และ
  `VGS = VG − VS = VD` เป็นแรงดันที่ได้จาก Drain (feedback จาก output กลับไป input)
  จึงให้ VGS บวกกับ e-MOSFET เมื่อ VDD/RD เหมาะสม และ Q ถูกกำหนดด้วย RD/VDD
  (RG มีผลกับ AC impedance แต่ไม่มีผลกับ DC ในอุดมคติ); ทั้งสองแบบใช้ negative feedback
  เพื่อรักษาเสถียรภาพของ Q แต่แหล่งที่มาของ VGS ต่างกัน (Source resistor vs Drain resistor)

### 6.5 เพราะเหตุใดผล Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?

เพราะการแก้สมการให้ได้รากจำนวนจริงเป็นเพียงเงื่อนไขทางคณิตศาสตร์ ยังต้องตรวจว่า
จุดนั้นอยู่ใน **Operating Region** และ **ขอบเขตแบบจำลอง** เช่น

- `VDS < VGS − VP` (JFET/d-MOSFET) หรือ `VDS < VGS − VT` (e-MOSFET) → FET อาจอยู่ใน
  Triode/Ohmic ไม่ใช่ Saturation สมการ Shockley/Square-law แบบ active จึงใช้ไม่ได้
  (ตัวอย่าง EE02 ที่ VDD = 6 V ได้ VDSQ = 0 V < 2 V → `region_fail`, ต้องเตือน)
- `VGS ≤ VT` (e-MOSFET) หรือ `VGS ≤ VP` (JFET/d-MOSFET) → Cutoff ไม่มีกระแส
- `VGS > 0` สำหรับ JFET → นอกขอบเขต Shockley (`model_limit` ไม่รายงาน Q-point)
- อาจไม่มีรากที่อยู่ในช่วงฟิสิกส์ (เช่น รากทั้งคู่หลุดช่วง VGS) → `no_solution`
- นอกจากนี้แบบจำลอง DC อุดมคติยังไม่รวม effect จริง เช่น channel-length modulation,
  mobility degradation, อุณหภูมิ, ค่าคลาดเคลื่อนของอุปกรณ์ (tolerances), การโหลด AC
  และกำลังไฟฟ้าที่สูญเสียไปเป็นความร้อน

ดังนั้นโปรแกรมจึงต้องรายงาน **status + warning** และห้ามประกาศ `model_valid` โดยไม่ผ่าน
region check (ER-02) และผู้ใช้ต้องตีความผลร่วมกับสมการและข้อจำกัดของแบบจำลองเสมอ
