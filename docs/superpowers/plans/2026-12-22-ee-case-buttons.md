# EE01–EE09 Case Buttons Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add EE01–EE09 buttons below the Calculate button so one click loads that case's values and immediately displays its results.

**Architecture:** Static HTML buttons in the existing form, styled as a 3×3 grid, wired in `static/app.js` to a factorized `applyCase(caseRef)` helper that reuses the existing preset data and `/api/analyze` flow. Existing inputs remain editable and the original preset button keeps working.

**Tech Stack:** Flask/Jinja HTML, vanilla JavaScript, CSS, Python `unittest` + Flask test client.

**Spec:** `docs/superpowers/specs/2026-12-22-ee-case-buttons-design.md`

## Global Constraints

- Keep Lab 05 routes and all existing Lab 06 API routes unchanged.
- Keep all form fields visible/editable; do not change EE01–EE09 values or solver behavior.
- Buttons must appear after the existing `.actions` (Calculate / load preset) block in the form.
- Existing tests must continue to pass (`py -m unittest discover -s tests -t .`).

## Review Focus

- Clicking the preset button after manually editing fields must still load the current device/bias preset.
- Clicking a case button must update both visible and hidden fields before calling `/api/analyze`; stale values from another device family (e.g. `idss` when switching to e-MOSFET) must not be submitted.
- Manual edits or device/bias changes must clear the active-case highlight so it never shows a case that no longer matches the form.
- The active button must be readable/accessible (`aria-pressed`) and wrap cleanly on narrow screens.
- Requests must remain race-safe (only the latest analysis response renders).

---

### Task 1: Add clickable EE01–EE09 case buttons

**Files:**
- Modify: `templates/index.html` (after `.actions` block)
- Modify: `static/style.css` (after `.secondary:hover`)
- Modify: `static/app.js` (preset/analyze wiring)
- Test: `tests/test_lab6_web.py` (page markup test + JS wiring assertions)
- Modify: `README.md` (usage mention)

**Interfaces:**
- Consumes: existing `PRESETS`, `CASE_REFS`, `loadPreset()`, `runAnalyze()` in `static/app.js`; existing `/api/analyze` endpoint.
- Produces: `applyCase(caseRef)` and `setActiveCase(caseRef)` in `static/app.js`; DOM `#case-picker` containing buttons with `data-case="EE01"` … `data-case="EE09"`.

- [ ] **Step 1: Write failing tests**

Add to `tests/test_lab6_web.py`:
- `test_index_has_nine_clickable_case_buttons_after_actions`: all `data-case="EE01"` … `EE09` present; `#case-picker` appears after `class="actions"`; buttons are `type="button"`.
- `test_case_buttons_have_labels_for_all_three_fet_families`: labels include JFET, d-MOSFET, e-MOSFET / expected bias names.
- Assert `/static/app.js` contains `applyCase`, `setActiveCase`, and a `data-case` click binding.

- [ ] **Step 2: Run tests to verify they fail**

Run: `py -m unittest tests.test_lab6_web -v`
Expected: new tests fail because buttons/JS helpers do not exist yet.

- [ ] **Step 3: Implement UI and behavior**

`templates/index.html`: after `</div>` closing `.actions`, add:
```html
<div class="case-picker" id="case-picker" role="group" aria-label="เลือกค่าตัวอย่าง EE01–EE09">
  <p class="case-picker-title">หรือกดเลือกกรณีศึกษา EE01–EE09</p>
  <div class="case-grid">
    <button type="button" class="case-btn" data-case="EE01" aria-pressed="false">EE01<small>JFET Fixed</small></button>
    ...
  </div>
</div>
```
(All nine cases with short labels matching `PRESETS`.)

`static/style.css`: add `.case-picker`, `.case-picker-title`, `.case-grid` (3 columns), `.case-btn` base/active styles matching blue palette, responsive 3 columns at narrow widths.

`static/app.js`:
- Select all `.case-btn`.
- `setActiveCase(caseRef)` toggles `.is-active` and `aria-pressed`.
- Factor current `loadPreset` body into `applyCase(caseRef)` that looks up `PRESETS[caseRef]`, sets device/bias with `updateBiasOptions()`, sets inputs, calls `updateFormVisibility()`, `updatePresetLabel()`, then runs analysis immediately.
- Case button click calls `applyCase(button.dataset.case)`.
- Existing `loadPresetBtn` calls `applyCase(currentCaseRef())`.
- `clearActiveCase()` called on manual `input`/`change` events; `initializeForm()` calls `setActiveCase(currentCaseRef())` after initial setup.

- [ ] **Step 4: Run tests to verify pass**

Run: `py -m unittest discover -s tests -t . -v`
Expected: `Ran 126+ tests ... OK`.

- [ ] **Step 5: Verify manually in browser**

Restart Flask, open `http://127.0.0.1:5000/`, click EE01, EE03, EE09; confirm fields update, results/status/graphs change, inputs can still be edited, and editing clears active highlight.

- [ ] **Step 6: Commit**

```bash
git add docs/superpowers/specs/2026-12-22-ee-case-buttons-design.md docs/superpowers/plans/2026-12-22-ee-case-buttons.md templates/index.html static/style.css static/app.js tests/test_lab6_web.py README.md
git commit -m "Add clickable EE01-EE09 case buttons to web app"
```
