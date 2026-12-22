# Lab 06 Design — FET Bias & Q-Point Analyzer

> ต่อยอดจาก Lab 05 (`jfet-analyzer`) — หน่วย interface: **mA / kΩ / V** และ **K ใน mA/V²**

## 1. เป้าหมาย

Web application ที่วิเคราะห์ DC Q-point ของ N-channel FET 3 ตระกูล ผ่าน 9 คู่ device–bias (EE01–EE09):

| Case | Device | Bias |
|---|---|---|
| EE01 | JFET | Fixed Bias |
| EE02 | JFET | Self-Bias |
| EE03 | JFET | Voltage-Divider |
| EE04 | d-MOSFET | Fixed Bias |
| EE05 | d-MOSFET | Self-Bias |
| EE06 | d-MOSFET | Voltage-Divider |
| EE07 | e-MOSFET | Fixed Bias |
| EE08 | e-MOSFET | Voltage-Divider |
| EE09 | e-MOSFET | Drain-to-Gate Feedback |

## 2. Approaches ที่พิจารณา

| เรื่อง | ทางเลือก | ที่เลือก |
|---|---|---|
| แก้สมการ | (A) Bisection 1D (B) Quadratic closed-form + กรอง physical root | **B** — JFET/dMOS Shockley และ eMOS Square-law จัดรูปเป็น quadratic ใน `I_D` ได้ตรง ๆ, ตรวจรากตามช่วง V_GS ทางฟิสิกส์ได้ชัด และอธิบายการแทนค่าใน UI ได้ |
| กราฟ | (A) matplotlib ฝั่งเซิร์ฟเวอร์เป็น PNG (B) canvas/SVG ฝั่ง client | **A** — ใช้ `matplotlib` ตัวเดียวกับ Lab 5, ออฟไลน์, test ตรวจข้อมูลเส้น/Q ได้ |
| โครงสร้างเว็บ | (A) แยกหน้าใหม่ทั้งหมด (B) ต่อยอด Flask เดิม | **B** — ใช้ Flask เดิม, เก็บ route Lab 5 (`/calculate`, `/plot.png`) ไว้ไม่ให้เทสต์เดิมพัง, หน้า `/` ใหม่เป็น analyzer ของ Lab 6 |
| Schematic | (A) ข้อความ relation อย่างเดียว (B) inline SVG ตาม device+bias | **B** — SVG สร้างฝั่งเซิร์ฟเวอร์ตามชนิด FET/วงจร + ค่าปัจจุบัน แยกสัญลักษณ์ JFET/dMOS/eMOS ชัดเจน |
| กราฟ 2 ใบ | แยก Transfer+Bias และ Drain Load Line เป็น 2 PNG | แสดงคู่กันในหน้าเว็บ อัปเดตเมื่อกดคำนวณ (และ auto เมื่อเปลี่ยนค่า) |

## 3. Equations & Operating Region

### Device model
- **JFET / d-MOSFET (Shockley)**: `I_D = I_DSS (1 − V_GS/V_P)²`, `I_DSS > 0`, `V_P < 0`
  - Cutoff: `V_GS ≤ V_P` → `I_D = 0`
  - JFET: `V_GS > 0` อยู่นอกขอบเขตแบบจำลอง → status `model_limit` (ไม่รายงาน Q-point)
  - d-MOSFET: ยอมให้ `V_GS > 0` ได้ (โหมด enhancement ภายใต้ Shockley)
- **e-MOSFET (Square-law)**: `I_D = K (V_GS − V_T)²` ในหน่วย mA/V²; Cutoff: `V_GS ≤ V_T` → `I_D = 0`; ต้องมี `V_T > 0`, `K > 0`

### Bias relation (ในหน่วย V, kΩ, mA)
| Bias | ความสัมพันธ์ |
|---|---|
| Fixed | `V_GS = V_G` (Source grounded, R_S = 0) |
| Self-Bias | `V_G = 0`, `V_GS = −I_D R_S` |
| Voltage Divider | `V_G = V_DD R2/(R1+R2)`, `V_GS = V_G − I_D R_S` |
| Drain Feedback (eMOS) | Source grounded, Gate ต่อ Drain ผ่าน R_G (`I_G≈0`): `V_GS = V_G = V_D = V_DD − I_D R_D` |

### Node voltages
`V_S = I_D R_S`, `V_D = V_DD − I_D R_D`, `V_DS = V_D − V_S = V_DD − I_D(R_D+R_S)`
(V_G ตาม bias: Fixed=`V_G`; Self=`0`; Divider=`V_DD R2/(R1+R2)`; Feedback=`V_D`)

### Region check
- JFET/dMOS (active): `V_DS ≥ V_GS − V_P`
- eMOS (active): `V_DS ≥ V_GS − V_T`
- ผ่าน → `status = model_valid`; ไม่ผ่าน → `status = region_fail` + warning “ไม่ใช่ Q-point ที่เชื่อถือได้”

### Status
`model_valid` · `cutoff` · `region_fail` · `model_limit` · `no_solution`
(รายงานตัวเลขเฉพาะกรณีที่แก้สมการได้; `model_limit`/`no_solution` ไม่รายงาน Q-point)

## 4. Input / Output Contract (Web API)

### Input (form/query)
| Field | หน่วย | ใช้เมื่อ | กติกา |
|---|---|---|---|
| `device` | — | ทุกกรณี | `jfet`, `dmos`, `emos` |
| `bias` | — | ทุกกรณี | `fixed`, `self`, `divider`, `feedback` (ต้องเข้ากันกับ device) |
| `vdd` | V | ทุกกรณี | > 0 |
| `rd` | kΩ | ทุกกรณี | ≥ 0 |
| `rs` | kΩ | self > 0; divider ≥ 0; fixed/feedback = 0 (grounded) |
| `vg` | V | fixed | ตัวเลข; JFET `> 0` → `model_limit` |
| `r1`, `r2` | kΩ | divider | > 0 |
| `rg` | kΩ | self, feedback | > 0 (default 1000; ไม่มีผลต่อ DC อุดมคติ เพราะ I_G≈0) |
| `idss` | mA | jfet, dmos | > 0 |
| `vp` | V | jfet, dmos | < 0 |
| `vt` | V | emos | > 0 |
| `k` | mA/V² | emos | > 0 |

### Output (`POST /api/analyze` → JSON)
```
{ "ok": true, "data": {
  "device", "device_label", "bias", "bias_label", "case_ref": "EE02",
  "inputs": { ...normalized with units... },
  "qpoint": { "idq_ma", "vgsq_v", "vdsq_v", "status", "model_valid",
              "saturation_checked", "in_saturation", "saturation_limit_v",
              "warnings": [...] },
  "node_voltages": { "vg_v", "vs_v", "vd_v", "vgs_v", "vds_v" },
  "explanation": ["ข้อความสมการ/การแทนค่า..."],
  "plot_urls": { "transfer": "...", "loadline": "..." },
  "schematic_url": "/schematic.svg?..."
} }
```
Error: `{ "ok": false, "errors": {field: "ข้อความไทย"}, "message": "..." }` HTTP 400

### Endpoints
- `GET /` — หน้าเว็บ Lab 6 (เลือก device/bias, ฟอร์ม dynamic, กราฟ 2 ใบ, schematic, ตารางผล, คำอธิบายสมการ)
- `POST /api/analyze` — คำนวณ JSON
- `GET /plot_transfer.png?...` — Transfer Curve + Bias Line + Q
- `GET /plot_loadline.png?...` — DC Drain Load Line + Q
- `GET /schematic.svg?...` — วงจรตาม device/bias/ค่า
- คงของ Lab 5: `POST /calculate`, `GET /plot.png` (backward compatible)

## 5. Module Boundaries

| ไฟล์ | หน้าที่ |
|---|---|
| `src/fet_analysis.py` | validated device models, 9 bias solvers, physical root filter, node voltages, status/warnings, explanation steps |
| `src/fet_plot.py` | สร้าง Figure/PNG 2 แบบ (Transfer+Bias, Drain Load Line) — ใช้ analysis เดียวกับผลคำนวณ |
| `src/schematic.py` | SVG schematic ต่อ device+bias (สัญลักษณ์ JFET/dMOS/eMOS ต่างกัน, wiring ตรงสมการ) |
| `app.py` | routes ใหม่ + parse/validate ฟอร์ม/query (mA/kΩ/V), คง routes Lab 5 |
| `templates/index.html`, `static/app.js`, `static/style.css` | UI: device/bias selector, ฟิลด์เฉพาะวงจร, ผลลัพธ์/กราฟ/คำอธิบาย, error รายช่อง |
| `tests/test_fet_analysis.py`, `tests/test_fet_plot.py`, `tests/test_schematic.py`, `tests/test_lab6_web.py` | TDD tests EE01–EE09, cutoff/region fail/model limit, sensitivity, กราฟ/Q marker, SVG, API/validation |
| `docs/lab06_validation.md` | Coverage EE01–EE09, Equation Consistency ≥3, Graphical Q, Sensitivity, Model Limits + ภาพหน้าจอ |

## 6. UI Sketch (text)

```
[ Header: FET Bias & Q-Point Analyzer — JFET / d-MOSFET / e-MOSFET ]
[ ซ้าย: ฟอร์ม ]                         [ ขวา: ผลลัพธ์ ]
 Device: [JFET v]  Bias: [Self-Bias v]   [badge: Saturation — Model Valid]
 (ฟิลด์เปลี่ยนตาม device/bias)              Warnings (ถ้ามี)
 IDSS (mA) [ 8 ]   VP (V) [ -4 ]          ตาราง Q-Point: IDQ, VGSQ, VDSQ
 VDD (V) [ 15 ]    RD (kΩ) [ 2 ]          ตาราง Node Voltages: VG, VS, VD, VDS
 RS (kΩ) [ 1 ]     RG (kΩ) [ 1000 ]       คำอธิบายสมการ / การแทนค่า
 [ คำนวณ / Calculate ]                    [Schematic SVG]
                                          [กราฟ Transfer+Bias] [กราฟ Drain Load Line]
```

## 7. Non-goals

- ไม่ทำ P-channel, AC analysis, MOSFET ระดับ SPICE, temperature/tolerance
- ไม่เปลี่ยน contract/validation ของ Lab 5 CLI (`src/cli.py`, `src/self_bias.py`)
- ไม่เพิ่ม dependency นอกจาก Flask + matplotlib ที่มีอยู่

## 8. Validation Plan

- Unit tests ครอบ EE01–EE09 พร้อมค่าอ้างอิงคำนวณมือ + node voltages + สถานะ
- Sensitivity: เพิ่ม `RS` → `ID` ลดลง; เพิ่ม `VG` → `ID` เพิ่ม; เพิ่ม `VT` → `ID` ลด; ลด `VG` ของ eMOS fixed ต่ำกว่า `VT` → Cutoff
- Model Limits: EE02 ลด VDD → VDS ไม่ผ่าน Saturation → `region_fail` + warning; EE07 VG < VT → `cutoff`; JFET VG > 0 → `model_limit`
- ภาพหน้าจอ EE01–EE09 + sensitivity + model limits จากหน้าเว็บจริงใน `outputs/lab06/`
- `docs/lab06_validation.md` ตามหัวข้อ Coverage / Equation Consistency / Graphical Q-point / Sensitivity / Model Limits
- ผลทดสอบจริง: `py -m unittest discover -s tests -t . -v` → `Ran 127 tests ... OK`
