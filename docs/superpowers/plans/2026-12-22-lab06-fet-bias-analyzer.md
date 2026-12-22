# Lab 06 Implementation Plan — FET Bias & Q-Point Analyzer

Design: `docs/lab06_design.md`

## Task 1 — Core analysis (`src/fet_analysis.py`) [TDD]
1. Write `tests/test_fet_analysis.py` first: EE01–EE09 expected values (IDQ, VGSQ, VDSQ, VG/VS/VD, status, saturation limit), cutoff cases, region fail (EE02 VDD=6), model limit (JFET VG>0, JFET divider VGS>0), invalid inputs, sensitivity (RS/VG/VT).
2. Verify RED (module missing).
3. Implement device models (Shockley JFET/dMOS, Square-law eMOS), quadratic physical-root solvers for 9 bias circuits, node voltages, status/warnings, explanation steps.
4. Verify GREEN (all tests).

## Task 2 — Graphs (`src/fet_plot.py`) [TDD]
1. Tests: build Figure for every device+bias (9 cases); Transfer/Bias figure contains device curve, bias line, Q marker at (VGSQ, IDQ); Load-line figure contains VDS–ID line through (0, VDD/(RD+RS)) and (VDD, 0), Q marker at (VDSQ, IDQ); PNG bytes signature.
2. Implement `build_transfer_figure(analysis)`, `build_loadline_figure(analysis)`, PNG wrappers with Agg.
3. Handle cutoff (Q on zero line), region_fail (marker still shown + annotation), model_limit/no_solution (no Q marker).

## Task 3 — Schematic (`src/schematic.py`) [TDD]
1. Tests: SVG returned for all 9 device+bias; distinct marker ids for `jfet`/`dmos`/`emos`; component labels (RD/RS/R1/R2/RG/VDD) match selected bias; no `RS` in Fixed/Feedback? (wiring grounded); all parameters escaped.
2. Implement server-side SVG diagrams for 9 combinations with correct symbols and labels.

## Task 4 — Flask routes (`app.py`) [TDD]
1. Tests `tests/test_lab6_web.py`: `/api/analyze` EE01–EE09 success; errors for missing/invalid fields/wrong device-bias combo; `/plot_transfer.png` & `/plot_loadline.png` return PNG; `/schematic.svg` returns SVG; page `/` has device/bias selects, dynamic fields, no CDN; Lab 5 routes `/calculate` & `/plot.png` still pass (`tests/test_web.py` index test updated to new UI).
2. Implement parser/validator, `/api/analyze`, plot/schematic routes (`GET` query string), keep old Lab 5 routes untouched.

## Task 5 — UI (`templates/index.html`, `static/app.js`, `static/style.css`)
1. Device + bias selectors; dynamic field visibility (device params, bias params, RG note).
2. Submit via `fetch("/api/analyze")`; render status badge, warnings, Q-point table, node voltages, explanation steps, schematic `<img>`, two graph `<img>`; per-field errors; auto-update on input change (debounced) + button.
3. Keep Thai UI, units explicit, responsive layout.

## Task 6 — Tests + verification
1. Run full suite: `py -m unittest discover -s tests -t . -v` — expect all green (Lab 5 60 + Lab 6 new).
2. Run Flask, exercise EE01–EE09 + sensitivity + cutoff/region-fail from browser; capture screenshots to `outputs/lab06/`.
3. Write `docs/lab06_validation.md` (Coverage, Equation Consistency ≥3, Graphical Q-point, Sensitivity, Model Limits, learning-question answers).
4. Update `README.md` (Lab 6 usage, endpoints, tests count, screenshots) and `docs/lab06_design.md` if implementation decisions change.

## Task 7 — Hand-off
- Do not commit/push; report files changed + verification evidence + commands for student to commit.
