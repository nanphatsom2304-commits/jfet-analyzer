# validation.md — ผลตรวจเทียบกับการคำนวณมือ

เครื่องมือ: `jfet-analyzer` (branch `feature/lab05-jfet-analyzer`)
สภาพแวดล้อม: Windows, Python 3.15.2, matplotlib 3.11.2
คำสั่งทดสอบอัตโนมัติ: `py -m unittest discover -s tests -t . -v` → `Ran 44 tests ... OK`

ทุกเคสด้านล่างรันด้วย CLI จริง (`py -m src.cli ...`) แล้วคัดลอก output มาตรง ๆ
ค่าที่ "คาดหวัง" คำนวณด้วยมือจากสมการ Shockley และสมการ Self-Bias ก่อนรันโปรแกรม

## สรุปผล

| Case | Input | Expected (คิดมือ) | Observed (โปรแกรม) | ผล |
|---|---|---|---|---|
| **J1** | I_DSS = 8 mA, V_P = −4 V, V_GS = 0 V | I_D = I_DSS = 8.000 mA | `ID = 8.000 mA [Saturation]` | **PASS** |
| **J2** | I_DSS = 8 mA, V_P = −4 V, V_GS = V_P = −4 V | Cutoff, I_D = 0.000 mA (ไม่ใช่ error) | `ID = 0.000 mA [Cutoff]`, exit 0 | **PASS** |
| **J3** | I_DSS = 8 mA, V_P = −4 V, V_GS = −2 V | I_D = 8(1 − 0.5)² = 2.000 mA | `ID = 2.000 mA [Saturation]` | **PASS** |
| **J4** | V_DD = 15 V, R_D = 2 kΩ, R_S = 1 kΩ, I_DSS = 8 mA, V_P = −4 V | I_DQ = 2.000 mA, V_GSQ = −2.000 V, V_DSQ = 9.000 V, Saturation | ตรงทุกค่า, `9.000 V >= 2.000 V PASS` | **PASS** |
| **J5** | เหมือน J4 แต่ V_DD = 6 V | I_DQ = 2.000 mA, V_GSQ = −2.000 V, V_DSQ = 0.000 V → ไม่ผ่าน Saturation → ต้องมี WARNING | `VDSQ = 0.000 V`, `FAIL`, `WARNING` ว่าแบบจำลองใช้ไม่ได้ | **PASS** |
| **J6** | V_P = +4 V (และอีกเคส V_GS = +1 V) | Error ชัดเจน ไม่คำนวณต่อ, exit 2 | `--vp ไม่ถูกต้อง: VP ต้องน้อยกว่า 0 V ...`, exit 2 | **PASS** |
| A1 (เสริม) | เหมือน J4 แต่ V_DD = 4 V | V_DS = 4 − 6 = −2.000 V → ไม่ผ่าน + เตือน V_DS ≤ 0 | `-2.000 V >= 2.000 V FAIL` + WARNING 2 ข้อ | **PASS** |
| A2 (เสริม) | เหมือน J4 แต่ R_S = 2 kΩ | I_DQ ≈ 1.219 mA (รากที่อยู่ในช่วง V_P..0) | `IDQ = 1.219 mA`, `PASS` | **PASS** |
| A3 (เสริม) | เหมือน J4 แต่ R_S = 1e308 kΩ | ค่าล้นตอนแปลงหน่วย → error, exit 2, ไม่พิมพ์ผลลัพธ์ | `ค่าที่ให้ทำให้ผลลัพธ์เกินขอบเขตตัวเลข`, exit 2, stdout ว่าง | **PASS** |

## การคำนวณมือ

### J1 — V_GS = 0 V

```
I_D = I_DSS (1 - V_GS/V_P)^2 = 8 (1 - 0/(-4))^2 = 8 mA
```

### J2 — V_GS = V_P (ขอบ Cutoff)

```
V_GS = V_P  ->  I_D = 8 (1 - (-4)/(-4))^2 = 8 (1 - 1)^2 = 0 mA
```

### J3 — V_GS = -2 V

```
I_D = 8 (1 - (-2)/(-4))^2 = 8 (1 - 0.5)^2 = 8 x 0.25 = 2 mA
```

### J4 — Self-Bias Q-point

สมการ Self-Bias (Gate ต่อกราวด์, I_G ≈ 0):

```
V_GS = -I_D R_S = -I_D x 1 kOhm      (I_D เป็น mA, R_S เป็น kOhm -> V)
I_D  = 8 (1 - V_GS/(-4))^2 = 8 (1 + V_GS/4)^2
```

แทน V_GS = -I_D:

```
I_D = 8 (1 - I_D/4)^2 = 8 - 4 I_D + 0.5 I_D^2
0.5 I_D^2 - 5 I_D + 8 = 0
I_D^2 - 10 I_D + 16 = 0
I_D = (10 ± sqrt(100 - 64)) / 2 = (10 ± 6) / 2  ->  I_D = 2 mA หรือ 8 mA
```

**ตรวจช่วงฟิสิกส์ V_P ≤ V_GS ≤ 0:**

| ราก | V_GS = -I_D R_S | อยู่ในช่วง V_P..0? |
|---|---|---|
| I_D = 8 mA | -8 V | ❌ (-8 < V_P = -4) → ทิ้ง |
| I_D = 2 mA | -2 V | ✅ |

```
V_GSQ = -2 mA x 1 kOhm = -2 V
V_DSQ = V_DD - I_DQ (R_D + R_S) = 15 - 2(2 + 1) = 9 V
ตรวจ Saturation: V_DS >= V_GS - V_P  ->  9 >= (-2) - (-4) = 2  ->  PASS
```

**คำตอบ:** I_DQ = 2.000 mA, V_GSQ = −2.000 V, V_DSQ = 9.000 V, Saturation

### J5 — ลด V_DD เหลือ 6 V

Q-point จากสมการ Shockley/Self-Bias **ไม่ขึ้นกับ V_DD** (V_DD อยู่ในสมการ V_DS เท่านั้น)
ดังนั้น I_DQ = 2 mA และ V_GSQ = −2 V เท่าเดิม แต่

```
V_DSQ = 6 - 2(2 + 1) = 0 V
ตรวจ Saturation: V_DS >= V_GS - V_P  ->  0 >= 2  ->  FAIL
```

V_DS = 0 V หมายความว่า JFET ไม่อยู่ในโหมด Saturation แล้ว (แรงดัน Drain-Source ไม่พอ)
ดังนั้น **ห้ามอ้างผลนี้เป็น Q-point** โปรแกรมจึงพิมพ์ค่าออกมาแต่กำกับด้วย `FAIL` + `WARNING`

### J6 — ค่านอกขอบเขตแบบจำลอง

| อินพุต | ผลที่ต้องเป็น | โปรแกรมทำ |
|---|---|---|
| V_P = +4 V | error (N-JFET ต้องมี V_P < 0) | `--vp ไม่ถูกต้อง: VP ต้องน้อยกว่า 0 V ...`, exit 2 |
| V_GS = +1 V | error (แบบจำลองใช้ถึง V_GS = 0) | `--vgs ต้องอยู่ในช่วง VP <= VGS <= 0`, exit 2 |

## Output จริงจากโปรแกรม

**J1**

```
IDSS = 8.000 mA    VP = -4.000 V    (N-channel JFET, Shockley model)
VGS = 0.000 V  ->  ID = 8.000 mA  [Saturation]
```

**J2**

```
VGS = -4.000 V  ->  ID = 0.000 mA  [Cutoff]
```

**J3**

```
VGS = -2.000 V  ->  ID = 2.000 mA  [Saturation]
```

**J4**

```
=== Self-Bias Q-Point ===
VDD = 15.000 V    RD = 2.000 kOhm    RS = 1.000 kOhm
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
Check: VDS >= VGS - VP  ->  9.000 V >= 2.000 V  PASS
สถานะ: Saturation - แบบจำลอง Shockley ใช้ได้
```

**J5**

```
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 0.000 V
Check: VDS >= VGS - VP  ->  0.000 V >= 2.000 V  FAIL
สถานะ: ไม่อยู่ใน Saturation
WARNING: VDS < VGS - VP: JFET ไม่อยู่ใน Saturation ดังนั้นแบบจำลอง Shockley
ไม่ใช้กับจุดนี้ ตัวเลขเหล่านี้ไม่ใช่ Q-point ที่เชื่อถือได้
```

**A1 (V_DD = 4 V)**

```
VDSQ = -2.000 V
Check: VDS >= VGS - VP  ->  -2.000 V >= 2.000 V  FAIL
สถานะ: ไม่อยู่ใน Saturation
WARNING: VDS < VGS - VP: JFET ไม่อยู่ใน Saturation ...
WARNING: VDS <= 0 V: วงจรจ่ายกระแสที่คำนวณได้ไม่พอ
```

**A2 (R_S = 2 kΩ) — ทดสอบว่าช่วงค้นหารากไม่ตัดคำตอบที่ถูกต้อง**

```
IDQ  = 1.219 mA
VGSQ = -2.438 V
VDSQ = 10.123 V
Check: VDS >= VGS - VP  ->  10.123 V >= 1.562 V  PASS
```

**A3 (R_S = 1e308 kΩ) — ค่าล้นตอนแปลงหน่วย**

```
stderr: ค่าที่ให้ทำให้ผลลัพธ์เกินขอบเขตตัวเลข
exit: 2   (stdout ว่าง ไม่มี PNG)
```

## หมายเหตุการตรวจ

- ทุกเคสที่ควรผ่าน Saturation ให้ `PASS` และไม่มี warning (`warnings == []`)
- J5, A1 เป็นเคสที่ **แบบจำลองไม่ครอบคลุม** — โปรแกรมไม่ฟ้องว่าสำเร็จ (ไม่มี false success)
- A2 ตรวจว่า Bisection ใช้ช่วงค้นหา `[0, min(I_DSS, |V_P|/R_S)]` ทำให้ไม่เลือก/ไม่ตัดรากที่อยู่
  นอกช่วง V_P ≤ V_GS ≤ 0 (เคสนี้ถ้าใช้เงื่อนไข sign change ของปลาย `[0, I_DSS]` จะถูก reject ผิด)
- A3 ตรวจว่าค่าที่เป็นตัวเลขจำกัดแต่ล้นตอนคูณ 1000 (kΩ → Ω) ถูกจับก่อนคำนวณ — ไม่มี traceback
- unit tests 60 ตัว (model/CLI 44 + Web UI 16) ครอบ J1–J6 + A1–A3 ซ้ำได้ด้วย
  `py -m unittest discover -s tests -t . -v`

## หลักฐานหน้าเว็บ (Web UI) — J1–J6

ภาพหน้าจอจากการรัน `py app.py` แล้วกรอกค่าบน `http://127.0.0.1:5000/` (ผลตรงกับตารางด้านบน):

| เคส | ผลบนหน้าเว็บ | ภาพ |
|---|---|---|
| J1 | VGS = 0 → ID = 8.000 mA, Region Saturation | `outputs/screenshots/J1.png` |
| J2 | VGS = −4 → ID = 0.000 mA, Region Cutoff | `outputs/screenshots/J2.png` |
| J3 | VGS = −2 → ID = 2.000 mA, Region Saturation | `outputs/screenshots/J3.png` |
| J4 | IDQ 2.000 mA, VGSQ −2.000 V, VDSQ 9.000 V, `9.000 V ≥ 2.000 V PASS` | `outputs/screenshots/J4.png` |
| J5 | VDD = 6 → VDSQ 0.000 V, `0.000 V ≥ 2.000 V FAIL` + WARNING | `outputs/screenshots/J5.png` |
| J6 | VP = 4 → error `VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET` | `outputs/screenshots/J6.png` |
