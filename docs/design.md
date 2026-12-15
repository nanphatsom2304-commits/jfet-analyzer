# design.md — JFET Analyzer (Lab 05)

> **Design reviewed and approved by me** — 15/12/2569 (เจ้าของโปรเจกต์, ก่อนเริ่มเขียนโค้ด)

## 1. Problem Statement

นักศึกษาปี 2 วิศวกรรมไฟฟ้าต้องหา Transfer Characteristic และจุดทำงาน Self-Bias ของ
N-channel JFET ด้วยมือ ซึ่งเสี่ยงต่อความผิดพลาด 4 แบบ

1. สับสนหน่วย (mA กับ A, kΩ กับ Ω)
2. แก้สมการกำลังสองแล้วเลือกคำตอบผิดช่วง (root ที่อยู่นอก V_P ≤ V_GS ≤ 0)
3. ใช้สมการ Shockley ในเงื่อนไขที่แบบจำลองไม่ครอบคลุม (เช่น V_DS ไม่พอสำหรับ Saturation)
4. ไม่รู้ว่าค่าที่ได้ "เชื่อถือได้" หรือไม่

`jfet-analyzer` เป็นเครื่องมือ Python ขนาดเล็กที่รับพารามิเตอร์ของ JFET และวงจร Self-Bias
แล้วคำนวณ/พล็อตผลพร้อมตรวจเงื่อนไขทางฟิสิกส์ เพื่อให้ตรวจคำตอบที่คิดด้วยมือได้อย่างรวดเร็ว
และเห็นชัดเจนว่าเมื่อใดที่แบบจำลองใช้ไม่ได้

**ผู้ใช้:** นักศึกษาวิศวกรรมไฟฟ้า (เจ้าของโปรเจกต์) ใช้ตรวจการบ้าน/แล็บ
**บริบทการใช้งาน:** Terminal 1 คำสั่ง + ไฟล์กราฟ PNG 1 ไฟล์

## 2. Goals / Non-Goals / Anti-Goals

**Goals**

- G1 คำนวณ I_D(V_GS) ตาม Shockley ได้ถูกต้องในช่วง V_P ≤ V_GS ≤ 0 และรู้จัก Cutoff
- G2 หา Q-point ของวงจร Self-Bias (Gate ต่อลงกราวด์, I_G ≈ 0) ได้คำตอบเดียวที่ถูกต้องทางฟิสิกส์
- G3 ตรวจเงื่อนไข Saturation (V_DS ≥ V_GS − V_P) และเตือนเมื่อแบบจำลองใช้ไม่ได้
- G4 ทุกค่าที่แสดงมีหน่วยกำกับ และมีจุดแปลงหน่วยเดียวในโค้ด
- G5 รันซ้ำได้ด้วยคำสั่งเดียวจาก README (reproducibility)

**Non-Goals**

- N1 ไม่ทำเว็บแอป/GUI/Flask
- N2 ไม่ทำ SPICE/ngspice หรือต่อกับ simulator ภายนอก
- N3 ไม่ทำ MOSFET, P-channel JFET, AC analysis, ความถี่, r_d, g_m
- N4 ไม่ทำ temperature effect, tolerance, Monte Carlo

**Anti-Goals** (ทำแล้วถือว่าล้มเหลว แม้โปรแกรมจะรันได้)

- A1 แสดงตัวเลขโดยไม่มีหน่วย หรือผสม mA กับ A ในสมการเดียวกันโดยไม่แปลง
- A2 รายงาน Q-point ว่า "สำเร็จ" ทั้งที่ V_DS ไม่ผ่านเงื่อนไข Saturation
- A3 เลือก root จากสมการกำลังสองโดยไม่ตรวจว่า V_P ≤ V_GS ≤ 0
- A4 แสดงกราฟที่แกนไม่มีหน่วยหรือไม่บอกว่าเส้นใดคือช่วงที่แบบจำลองใช้ได้

## 3. Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | รับพารามิเตอร์ I_DSS, V_P (และ V_GS ถ้าต้องการจุดเดียว) เพื่อสร้าง Transfer Curve |
| FR-02 | ตรวจสอบความถูกต้องของพารามิเตอร์และหน่วยก่อนคำนวณทุกครั้ง (ดู §5) |
| FR-03 | คำนวณ I_D ตาม Shockley `I_D = I_DSS (1 − V_GS/V_P)²` ในช่วง V_P ≤ V_GS ≤ 0 |
| FR-04 | จัดการ V_GS ≤ V_P เป็น **Cutoff** (I_D = 0) ไม่ใช่ error |
| FR-05 | สร้างกราฟ I_D (mA) vs V_GS (V) ครอบช่วง V_P ถึง 0 พร้อมหน่วยบนแกนและชื่อเรื่อง |
| FR-06 | รับ V_DD, R_D, R_S เพื่อแก้สมการ Self-Bias `V_GS = −I_D R_S` ร่วมกับ Shockley |
| FR-07 | รายงาน I_DQ, V_GSQ, V_DSQ พร้อมหน่วย mA/V |
| FR-08 | ตรวจ V_DS ≥ V_GS − V_P แล้วแสดง PASS หรือ WARNING |
| FR-09 | ปักจุด Q ลงบนกราฟ Transfer Curve (เมื่อคำนวณ Self-Bias ด้วย) |
| FR-10 | บันทึกกราฟเป็นไฟล์ PNG ที่ระบุได้ (ค่าเริ่มต้น `outputs/transfer_curve.png`) |

## 4. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | ใช้ Python Standard Library + matplotlib เท่านั้น ไม่ต้องต่ออินเทอร์เน็ต ไม่ใช้ SciPy/NumPy/Pandas/Flask |
| NFR-02 | หน่วย mA, kΩ, V ตลอด interface; แปลงเป็น SI เฉพาะภายใน `units.py` ที่เดียว |
| NFR-03 | ทุกฟังก์ชันมี docstring ระบุ input, output และหน่วย; ความยาว ≤ ~25 บรรทัด |
| NFR-04 | รันจบใน < 2 วินาที บน Python 3.10+ (ทดสอบบน 3.15.2) ไม่ต้องใช้ GUI (headless ได้) |
| NFR-05 | ข้อความ error/warning เป็นภาษาไทยที่นักศึกษาอ่านแล้วรู้ว่าต้องแก้อะไร |

## 5. Input / Output Contract

### 5.1 หน่วยทั้งระบบ (ตัดสินแล้ว)

**mA / kΩ / V** — เลือกหนึ่งระบบและใช้ตลอดทั้งโปรแกรม ไม่ผสมกับ SI ที่หน้าจอ
การแปลงเป็น SI (A, Ω) เกิดภายใน `src/units.py` เท่านั้น เพื่อให้สมการ V = I·R ใช้หน่วยตรงกัน

### 5.2 Input (command line)

| Flag | ความหมาย | หน่วย | ช่วงที่ยอมรับ | จำเป็น |
|---|---|---|---|---|
| `--idss` | กระแสอิ่มตัว I_DSS | mA | > 0 | ใช่ |
| `--vp` | Pinch-off voltage V_P | V | < 0 (ห้าม 0) | ใช่ |
| `--vgs` | แรงดัน Gate-Source จุดเดียว (ใช้เทียบกับที่คิดมือ) | V | V_P ≤ V_GS ≤ 0 (ถ้า ≤ V_P = Cutoff) | ไม่ |
| `--vdd` | แหล่งจ่าย V_DD | V | > 0 | เมื่อทำ Self-Bias |
| `--rd` | Drain resistor R_D | kΩ | ≥ 0 | เมื่อทำ Self-Bias |
| `--rs` | Source resistor R_S | kΩ | > 0 | เมื่อทำ Self-Bias |
| `--plot` | path ของไฟล์กราฟ | — | ค่าเริ่มต้น `outputs/transfer_curve.png` | ไม่ |
| `--samples` | จำนวนจุดบนกราฟ | จุด | ≥ 2, ค่าเริ่มต้น 201 | ไม่ |

กติกา: ถ้าให้ `--vdd`, `--rd`, `--rs` ต้องให้ครบทั้งสาม (ไม่ครบ → error)
ถ้าไม่ให้ทั้งสาม → ทำเฉพาะ Transfer Curve

ถ้าให้ `--vgs` พร้อมกับชุด Self-Bias ครบทั้งสาม: แสดง **ทั้งสองผล** — จุดเดี่ยวในบล็อก Transfer
(พร้อมบรรทัดเทียบกับ Q-point) และ Q-point จาก solver บนกราฟใช้ marker ต่างกัน:
`x` = จุดที่ผู้ใช้ป้อน, `o` = Q-point จาก solver

### 5.3 Output

1. **ตารางบนหน้าจอ** (stdout) — ค่าอินพุตที่ใช้, ผล Transfer, ผล Q-point, ผลตรวจ Saturation
2. **ไฟล์ PNG** — Transfer Curve พร้อมแกนที่มีหน่วย และจุด Q (ถ้ามี)
3. **Exit code** — `0` สำเร็จ (แม้มี WARNING), `2` input ไม่ถูกต้อง (ไม่มีผลลัพธ์ใด ๆ ออกมา)

ตัวอย่างหน้าจอ (Self-Bias, J4)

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

ตัวอย่างเมื่อไม่ผ่านเงื่อนไข (J5, V_DD = 6 V)

```
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 0.000 V
Check: VDS >= VGS - VP  ->  0.000 V >= 2.000 V  FAIL
สถานะ: ไม่อยู่ใน Saturation
WARNING: VDS < VGS - VP: JFET ไม่อยู่ใน Saturation ดังนั้นแบบจำลอง Shockley
         ไม่ใช้กับจุดนี้ ตัวเลขเหล่านี้ไม่ใช่ Q-point ที่เชื่อถือได้
```

ถ้าใส่ `--vgs` มาพร้อมชุด Self-Bias จะมีบล็อกเทียบเพิ่ม

```
=== Hand Check Point ===
VGS = -2.000 V  ->  ID = 2.000 mA
Compared with Q-point (VGSQ = -2.000 V, IDQ = 2.000 mA)  ->  MATCH
```

(ถ้าต่างกันเกิน 1e-6 mA จะแสดง `DIFFERS` พร้อมผลต่าง เพื่อให้รู้ว่าเครื่องคิดมือหรือโปรแกรมผิด)

### 5.4 กรณีที่ไม่สามารถให้คำตอบได้ (ต้องไม่เดา)

| สภาวะ | ผลลัพธ์ |
|---|---|
| `--vp` ≥ 0 | Error: `VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET` (exit 2) |
| `--idss` ≤ 0 | Error: `IDSS ต้องมากกว่า 0 mA` (exit 2) |
| `--vgs` > 0 | Error: `VGS ต้องอยู่ในช่วง VP <= VGS <= 0` (exit 2) |
| `--vgs` ≤ V_P | Cutoff: `ID = 0.000 mA` (ไม่ใช่ error) |
| `--rs` ≤ 0, `--vdd` ≤ 0, `--rd` < 0 | Error ตามชื่อฟิลด์ (exit 2) |
| ค่าไม่ใช่ตัวเลข / ขาด flag ที่จำเป็น | Error (exit 2) |
| ค่าที่ทำให้ผลลัพธ์เป็น inf/nan (ตัวเลขเกินขอบเขต หรือล้นตอนแปลงหน่วย เช่น `--rs 1e308`) | Error: `ค่าที่ให้ทำให้ผลลัพธ์เกินขอบเขตตัวเลข` (exit 2) |
| Self-Bias ลู่เข้าแต่ I_DQ น้อยกว่า 1e-6 × I_DSS | พิมพ์ค่าตามปกติ + WARNING ว่าอุปกรณ์เกือบ Cutoff (R_S สูงเกินไป) |
| Self-Bias ลู่เข้าแต่ V_DS ≤ 0 | พิมพ์ค่าทั้งสาม, FAIL, exit 0, **WARNING เพิ่มอีกข้อ** ว่า V_DS ≤ 0 (วงจรจ่ายกระแสที่คำนวณได้ไม่พอ) |
| Self-Bias ไม่ลู่เข้า (defensive — ดู §8) | สถานะ: `ไม่พบจุดทำงาน`, warning, **ไม่พิมพ์** IDQ/VGSQ/VDSQ, ไม่ปัก marker, ยังบันทึก PNG (เส้นโค้งอย่างเดียว) |

## 6. Architecture / Data Flow

```mermaid
flowchart LR
    A["CLI arguments<br/>IDSS, VP, VGS, VDD, RD, RS<br/>(mA, kOhm, V)"] --> B["Validate<br/>units + ranges"]
    B -->|invalid| E["Error message<br/>exit code 2<br/>no result"]
    B -->|valid| C["Unit conversion<br/>mA -> A, kOhm -> Ohm<br/>(units.py)"]
    C --> D1["Transfer model<br/>Shockley I_D(V_GS)<br/>(jfet_model.py)"]
    C --> D2["Self-bias solver<br/>bisection on I_D<br/>(self_bias.py)"]
    D1 --> F1["Curve samples<br/>V_GS, I_D"]
    D2 --> F2["Q-point<br/>IDQ, VGSQ, VDSQ"]
    F2 --> G["Region check<br/>VDS >= VGS - VP"]
    G -->|pass| H["สถานะ: Saturation"]
    G -->|fail| I["WARNING<br/>แบบจำลองใช้ไม่ได้"]
    F1 --> J["Plot PNG<br/>ID(mA) vs VGS(V)<br/>+ Q marker"]
    F2 --> J
    H --> K["Console table"]
    I --> K
    J --> L["outputs/transfer_curve.png"]
```

**หลักการแบ่งโมดูล:** แยก "ตรวจ/แปลงหน่วย" ออกจาก "ฟิสิกส์" และแยก "ฟิสิกส์" ออกจาก "การแสดงผล"
เพื่อให้ทดสอบแต่ละชั้นได้โดยไม่ต้องเปิดกราฟ

| Module | รับผิดชอบ | ไม่รับผิดชอบ |
|---|---|---|
| `src/units.py` | แปลง mA↔A, kΩ↔Ω, จัดรูปแบบตัวเลข + หน่วย | ฟิสิกส์, I/O |
| `src/jfet_model.py` | Shockley current, แบ่งช่วง (Cutoff / Saturation range), สร้างจุดกราฟ | argparse, พล็อต |
| `src/self_bias.py` | bisection หา I_DQ, คำนวณ V_GSQ/V_DSQ, ตรวจ Saturation, สร้าง warning | การพิมพ์, พล็อต |
| `src/plot.py` | วาดกราฟ + ปัก Q, บันทึก PNG (Agg backend) | คำนวณ |
| `src/cli.py` | argparse, validate, เรียกโมดูล, พิมพ์ผล, exit code | คำนวณฟิสิกส์เอง |

## 7. Function Contracts

```
units.py
  ma_to_a(value_ma: float) -> float            # mA -> A
  kohm_to_ohm(value_kohm: float) -> float      # kOhm -> Ohm
  fmt(value: float, unit: str, digits: int = 3) -> str   # "2.000 mA"

jfet_model.py
  shockley_current(idss_a: float, vp_v: float, vgs_v: float) -> float
      # คืน I_D [A]; ถ้า vgs_v <= vp_v คืน 0.0 (Cutoff)
      # โยน ValueError ถ้า vgs_v > 0 หรือ vp_v >= 0 (นอกแบบจำลอง)
  transfer_curve(idss_a: float, vp_v: float, samples: int = 201) -> list[tuple[float, float]]
      # คืน [(vgs_v, id_a), ...] ตั้งแต่ VP ถึง 0 V (รวมปลายทั้งสอง)
  classify(vgs_v: float, vp_v: float) -> str    # "cutoff" | "saturation_range"

self_bias.py
  solve_self_bias(vdd_v, rd_ohm, rs_ohm, idss_a, vp_v) -> SelfBiasResult
  @dataclass SelfBiasResult:
      idq_a: float; vgsq_v: float; vdsq_v: float
      saturation_limit_v: float      # VGS - VP
      in_saturation: bool
      converged: bool
      warnings: list[str]
```

## 8. Self-Bias Solver Algorithm (Bisection)

แก้ `f(I_D) = I_D − I_DSS (1 + I_D R_S / V_P)² = 0` (ได้มาจากการแทน V_GS = −I_D R_S)

**ช่วงค้นหา (physical bracket):** `[0, hi]` โดย `hi = min(I_DSS, |V_P| / R_S)`

เหตุผล: ในช่วงนี้ V_GS อยู่ใน [V_P, 0] ซึ่งเป็นช่วงที่แบบจำลองใช้ได้ และ
`f′(I_D) = 1 − 2 I_DSS (1 + I_D R_S/V_P)(R_S/V_P) > 0` (เพราะ V_P < 0, R_S > 0)
ดังนั้น f เพิ่มขึ้นตลอดช่วง → มีรากได้ **ไม่เกินหนึ่งราก** และ `f(0) = −I_DSS < 0` เสมอ

- `hi = |V_P|/R_S` (กรณี `|V_P|/R_S ≤ I_DSS`): `f(hi) = hi > 0` → มีรากแน่นอน
- `hi = I_DSS` (กรณี `I_DSS < |V_P|/R_S`): `f(hi) = I_DSS [1 − (1 + I_DSS R_S/V_P)²] ≥ 0`
  เพราะ `I_DSS R_S/V_P ∈ [−1, 0)` → มีรากแน่นอน (เท่ากับ 0 เมื่อ `I_DSS = |V_P|/R_S`)

**ห้ามใช้ `f(0)·f(I_DSS) < 0` เป็นเงื่อนไขเดียว** — เคาน์เตอร์อย่าง I_DSS = 8 mA, V_P = −4 V,
R_S = 2 kΩ มี `f(0) = −8 mA` และ `f(I_DSS) = −64 mA` (เครื่องหมายเดียวกัน) แต่มี Q-point
ที่ I_D ≈ 1.219 mA / V_GS ≈ −2.438 V จริง (และเคส J4 มี `f(I_DSS) = 0` พอดี)
การเช็คเฉพาะปลายทั้งสองจะทำให้ reject input ที่ถูกต้อง

ขั้นตอน

1. คำนวณ `hi = min(I_DSS, |V_P|/R_S)`; ถ้า `hi ≤ 0` → `converged = False`
2. Bisection บน `[0, hi]` สูงสุด 200 รอบ หรือจน `hi − lo < 1e-12 A`
3. **ตรวจซ้ำหลังลู่เข้า** (ห้ามข้ามขั้นนี้):
   - `|f(I_DQ)| ≤ 1e-9 A`
   - `0 < I_DQ ≤ hi`
   - `V_P ≤ V_GSQ ≤ 0`
   ถ้าข้อใดไม่ผ่าน → `converged = False` (เส้นทางนี้เป็น defensive เท่านั้น ตามเหตุผลข้างบน)
4. คำนวณ `V_DSQ = V_DD − I_DQ (R_D + R_S)` และ `V_GS − V_P`
5. `in_saturation = V_DSQ >= V_GSQ − V_P`; ถ้า `V_DSQ <= 0` เพิ่ม warning แยกอีกข้อ

เหตุผลที่ใช้ Bisection แทนสูตรกำลังสอง: โจทย์ห้ามเลือก root โดยไม่ตรวจช่วง และ Bisection
อธิบายได้ใน 3 บรรทัด — รากที่อยู่นอกช่วงฟิสิกส์อยู่นอกช่วงค้นหา จึงไม่มีทางถูกเลือก

## 9. Approaches ที่พิจารณา

| # | ทางเลือก | ข้อดี | ข้อเสีย | ผล |
|---|---|---|---|---|
| A1 | ไฟล์เดียว `jfet.py` ทำทุกอย่าง | เขียนเร็ว | ทดสอบแยกไม่ได้, หน่วยปนกับฟิสิกส์, อธิบายยาก | ไม่เลือก |
| A2 | แยกโมดูลตามชั้น (units / model / solver / plot / cli) | ตรวจสอบและทดสอบแยกชั้นได้, ตรงตาม data flow ในโจทย์ | ไฟล์มากกว่าเล็กน้อย | **เลือก** |
| A3 | Jupyter notebook | เห็นกราฟทันที | รันซ้ำ/ตรวจ diff ยาก, ไม่ตรงกับ "คำสั่งเดียว" | ไม่เลือก |

**หน่วย:** เลือก mA/kΩ/V (จาก 3 ทางเลือกที่คุยกัน) เพราะตรงกับโจทย์ J4 และเหลือจุดแปลงหน่วยเดียว

## 10. Acceptance Criteria

| ID | Input | Expected | ตรวจด้วย |
|---|---|---|---|
| AC-01 (J1) | I_DSS = 8 mA, V_P = −4 V, V_GS = 0 V | I_D = 8.000 mA | หน้าจอ + `test_j1` |
| AC-02 (J2) | I_DSS = 8 mA, V_P = −4 V, V_GS = −4 V | Cutoff, I_D = 0.000 mA, ไม่มี error | หน้าจอ + `test_j2` |
| AC-03 (J3) | V_GS = −2 V | I_D = 2.000 mA | หน้าจอ + `test_j3` |
| AC-04 (J4) | V_DD = 15 V, R_D = 2 kΩ, R_S = 1 kΩ, I_DSS = 8 mA, V_P = −4 V | I_DQ = 2.000 mA, V_GSQ = −2.000 V, V_DSQ = 9.000 V, PASS | หน้าจอ + `test_j4` |
| AC-05 (J5) | เหมือน J4 แต่ V_DD = 6 V | V_DSQ = 0.000 V, FAIL, มี WARNING ว่าแบบจำลองใช้ไม่ได้ | หน้าจอ + `test_j5` |
| AC-06 (J6) | V_P = +4 V หรือ V_GS = +1 V | Error message ชัดเจน, exit 2, ไม่มีผลลัพธ์ | หน้าจอ + `test_j6` |
| AC-07 | รันคำสั่งจาก README | เกิด `outputs/transfer_curve.png` ที่มีแกน `VGS (V)`, `ID (mA)` และจุด Q | เปิดไฟล์ |
| AC-08 | ไม่ใส่ `--idss` | Error + exit 2 | หน้าจอ |
| AC-09 | `--samples 2` | กราฟมี 2 จุด ไม่ crash | หน้าจอ |
| AC-10 | V_DD = 15 V, R_D = 2 kΩ, R_S = **2 kΩ** (ช่วงค้นหา hi = 2 mA) | I_DQ ≈ 1.219 mA, V_GSQ ≈ −2.438 V, V_DSQ ≈ 10.123 V, PASS (ไม่ถูก reject) | `test_j10` |
| AC-11 | เหมือน J4 แต่ V_DD = 4 V | V_DSQ = −2.000 V, FAIL, มี warning ว่า V_DS ≤ 0 | `test_j11` |
| AC-12 | `--vgs -2` พร้อมชุด Self-Bias ครบ | พิมพ์บล็อก Hand Check เป็น `MATCH` และกราฟมี 2 marker | หน้าจอ |

**Hand check ของ J4 (ใช้ตรวจโปรแกรม):**

V_GS = −I_D R_S = −I_D (kΩ, mA → V)
I_D = 8(1 − V_GS/(−4))² = 8(1 + V_GS/4)²
แทน V_GS = −I_D → I_D = 8 − 4 I_D + 0.5 I_D² → I_D² − 10 I_D + 16 = 0 → I_D = 2 หรือ 8 mA
I_D = 8 mA ให้ V_GS = −8 V < V_P → **ใช้ไม่ได้**; I_D = 2 mA ให้ V_GS = −2 V ✓
V_DS = 15 − 2(2 + 1) = 9 V, V_GS − V_P = 2 V → 9 ≥ 2 → Saturation ✓

## 11. Design Decisions (ผมตัดสินใจเอง)

1. **CLI + argparse** ไม่ใช้ notebook — ตรงกับ NFR/G5 และตรวจ diff ได้
2. **`python -m src.cli`** โดยให้ `src/` เป็น package (`__init__.py`) — import ตรงกันทั้งโปรแกรมและ test
3. **ไม่มีค่าเริ่มต้นของ `--idss`/`--vp`** — บังคับพิมพ์ เพื่อไม่ให้ค่าค้างจากรันครั้งก่อนกลายเป็นผลลัพธ์เงียบ ๆ
4. **Warning ไม่ทำให้ exit code เปลี่ยน** — ยังเป็น 0 เพราะโปรแกรมทำงานสำเร็จ แต่ผลไม่ใช่ Q-point ที่เชื่อถือได้
5. **Bisection** ตาม §8 ไม่ใช้สูตรกำลังสอง
6. **matplotlib ใช้ backend `Agg` เมื่อบันทึกไฟล์** — รันได้บนเครื่องที่ไม่มีจอ
7. **เพิ่ม `tests/test_jfet.py` (unittest, ไม่บังคับโดยโจทย์)** — ใช้ยืนยัน AC-01…AC-06 ซ้ำได้ และเป็นหลักฐานใน `validation.md`
8. **ช่วงค้นหารากมาจากขอบเขตฟิสิกส์ ไม่ใช่จากปลาย [0, I_DSS]** (§8) — กันการ reject input ที่ถูกต้อง
9. **`--vgs` ใช้ร่วมกับ Self-Bias ได้** และแสดงผลเทียบให้ (MATCH/DIFFERS) เพราะจุดประสงค์ของเครื่องมือคือตรวจค่าที่คิดมือ
10. **`V_DS ≤ 0` ยัง exit 0 แต่มี warning เพิ่มแยกจาก "ไม่ถึง Saturation"** — ทั้งสองกรณีไม่ใช่ Q-point แต่สาเหตุต่างกัน
11. **`converged = False` ไม่พิมพ์ตัวเลข Q-point เลย** (ไม่ใช้ค่า placeholder) และกราฟยังถูกบันทึกโดยไม่มี marker

## 12. โครงสร้างไฟล์

```
jfet-analyzer/
├── README.md
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── units.py
│   ├── jfet_model.py
│   ├── self_bias.py
│   ├── plot.py
│   └── cli.py
├── tests/
│   └── test_jfet.py
├── docs/
│   ├── ideas.md
│   ├── design.md          # ไฟล์นี้
│   └── validation.md
└── outputs/
    └── transfer_curve.png
```

## 13. สิ่งที่เหลือให้ผู้สร้างตัดสินเอง

- สี/สไตล์กราฟ, ตำแหน่งคำอธิบาย (legend), การแรเงาช่วงที่แบบจำลองใช้ได้
- ถ้อยคำภาษาไทยของข้อความ error/warning (ความหมายต้องตรง §5.4)
- จำนวนหลักทศนิยมในการแสดงผล (ต้องไม่ทำให้ค่าที่ต่างกันเล็กน้อยดูเท่ากัน)
- จำนวนตัวอย่างเริ่มต้นบนกราฟ (กำหนดไว้ 201 จุด)

## 14. Addendum — หน้าเว็บ (Web UI) เพิ่มภายหลัง

หลังส่งงาน CLI เสร็จ เจ้าของโปรเจกต์ขอเพิ่ม **หน้าเว็บ Flask** เข้ามาใน repo เดียวกัน
เพื่อกรอกค่า/ดู Input–Output และกราฟได้จากเบราว์เซอร์ (`app.py`, `templates/`,
`static/`, `tests/test_web.py`) โดย:

- ใช้โมดูลคำนวณเดิม (`src/jfet_model.py`, `src/self_bias.py`, `src/units.py`,
  `src/plot.py`) — ไม่มีสมการหรือ validation ชุดที่สอง
- หน่วย mA / kΩ / V และ contract §5 เดิมทุกข้อ (error เมื่อ V_P ≥ 0 หรือ V_GS > 0,
  ค่าล้นหลังแปลงหน่วยถูกจับก่อนคำนวณ, Warning เมื่อไม่อยู่ใน Saturation)
- หน้าเว็บทำหน้าที่เป็น presentation layer เท่านั้น จึงปรับ N1/NFR-01 (เดิมไม่ทำ Flask)
  เป็นการเพิ่มเติมหลังอนุมัติแบบ CLI; แกน CLI ยังใช้ Standard Library + matplotlib เหมือนเดิม
- ภาพหน้าจอ J1–J6 จากหน้าเว็บอยู่ที่ `outputs/screenshots/`
