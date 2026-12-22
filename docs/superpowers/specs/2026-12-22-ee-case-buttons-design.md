# EE01–EE09 Case Buttons — Design

## Intent

Make the Lab 06 web app demo-friendly: a visitor can click any of the nine
reference cases directly and immediately see its inputs, Q-point, graphs, and
schematic without first choosing the FET/bias combination or typing values.

## Goals

- Show nine clearly labeled buttons, EE01–EE09, directly below the existing
  **คำนวณ / Calculate** action area in the input panel.
- Clicking a case button loads that case's device, bias, and parameter values
  into the form, then runs `/api/analyze` automatically.
- Keep all existing form fields visible/editable and keep the existing
  "โหลดค่าตัวอย่าง EE0x" button working.
- Highlight the selected case button; clear the highlight when the user edits
  any input or changes device/bias manually.
- No backend, solver, or equation changes.

## Non-goals

- No URL routing or server-side case pages.
- No change to the EE01–EE09 reference values or validation rules.
- No new API endpoint.

## Approach

Add a 3×3 grid of static buttons (`data-case="EE01"` … `data-case="EE09"`)
inside the existing form, after the `.actions` row. Each button shows the case
code and a short device/bias label.

In `static/app.js`, extract an explicit `applyCase(caseRef)` helper from the
existing preset loader. Clicking a case button sets the device/bias selectors,
applies all preset inputs, updates visibility/labels, and calls `runAnalyze()`
immediately. Keep the existing button wired through the same helper. Add
`aria-pressed`/active styling for the current case, and clear it on manual
`input`/`change` events.

## Constraints

- Preserve the current Lab 05 routes and Lab 06 API/UI behavior.
- Unit tests cover presence/order of the nine buttons and the preset wiring.
