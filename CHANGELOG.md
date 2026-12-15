# Changelog

## v1.0.0 — 2026-12-12

- Automated Excel workbook (`change-request-template.xlsx`): Dashboard with
  KPI tiles and charts, a Change Log with dropdowns and conditional
  formatting (overdue pending, approved with no approver), a one-page
  Change Request Form, and an Instructions sheet.
- Change request template in CSV and Markdown (17 fields, six statuses),
  with a fictional worked example (Northstar Retail POS rollout).
- Offline validator: approved changes must name an approver, a decision date
  and a quantified impact; rejected/deferred/pending changes must not move
  the baseline; pending requests ageing past 14 days are flagged; baseline
  totals count approved + implemented changes only.
- `--json`, `--report`, `--strict`, `--today`/`--as-of`, `--aging-days`,
  `--budget`, `--contingency`; exit codes 0/1/2.
- Worked clean example, deliberately broken example, blank template.
- 30-minute change-control workshop guide. 55 tests, standard library only.
