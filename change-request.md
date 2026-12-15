# Change request log — Northstar Retail POS rollout (fictional worked example)

One row per change request. Only **Approved** and **Implemented** changes move the baseline;
rejected, deferred and pending requests stay on record with the baseline untouched.

Baseline impact of the approved + implemented changes below: **+10 days, +32,700 cost**.

| CR ID | Title | Date Raised | Raised By | Category | Description | Reason | Impact Scope | Impact Days | Impact Cost | Priority | Status | Decision Date | Approved By | Implementation Status | Baseline Updated | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CR-001 | Add offline mode for store tills | 2026-09-08 | Priya Nair | Scope | Tills keep selling when the store network drops and sync when it returns | Two pilot stores lost sales during network outages in August | Adds offline queue and sync to the till software | 10 | 18000 | High | Implemented | 2026-09-15 | Maya Chen (steering board) | Done | Yes | Live in all pilot stores since 2026-10-20 |
| CR-002 | Buy extra barcode scanners for stockrooms | 2026-09-29 | Tomas Berg | Budget | One extra scanner per stockroom for goods-in checks | Stockroom queues at delivery time delayed shelf replenishment | No scope change; hardware only | 0 | 9500 | Medium | Approved | 2026-10-06 | Maya Chen (steering board) | In progress | Yes | First batch delivered; rest due 2026-12-18 |
| CR-003 | Move pilot launch by one week | 2026-10-12 | Sofia Marino | Schedule | Pilot starts 2026-11-09 instead of 2026-11-02 | Avoids the annual stocktake weekend in pilot stores | Same scope one week later; saves weekend overtime | 5 | -4000 | High | Implemented | 2026-10-19 | Maya Chen (steering board) | Done | Yes | Pilot launched on the new date |
| CR-004 | Add a loyalty app to the rollout | 2026-10-05 | Jonas Weber | Scope | Customer loyalty app launched with the new tills | Marketing asked to bundle the app with the POS launch | Would add a whole new customer-facing product | 20 | 45000 | Medium | Rejected | 2026-10-26 | Maya Chen (steering board) | N/A | No | Revisit as its own project next year |
| CR-005 | Extra accessibility audit of the till screens | 2026-10-27 | Aisha Rahman | Quality | Independent accessibility audit before national rollout | Internal checks may miss screen-reader and contrast issues | Adds audit and fix time before rollout | 3 | 6000 | Medium | Deferred | 2026-11-03 | Maya Chen (steering board) | N/A | No | Deferred to January; audit slot held |
| CR-006 | Accept gift cards at the new tills | 2026-12-08 | Priya Nair | Scope | Gift card sales and redemption on the new tills | Stores sell gift cards today and expect parity at launch | Adds gift card module and finance reconciliation | 7 | 12000 | High | Proposed |  |  | Not started | No | Waiting for finance sign-off on reconciliation |
| CR-007 | Extra training day for store managers | 2026-12-10 | Lena Fischer | Budget | One extra hands-on training day per region | Managers asked for more practice before go-live | No scope change; trainer and venue costs | 2 | 3500 | Medium | Under review |  |  | Not started | No | Quotes requested from two training providers |
| CR-008 | Second installer team for the rollout | 2026-10-20 | Tomas Berg | Resource | Add a second installation team for six weeks | One team could not cover the store schedule before the holidays | Same scope delivered faster | -5 | 8000 | High | Implemented | 2026-10-27 | David Osei (programme board) | Done | Yes | Rollout finished five days early |
| CR-009 | Quieter receipt printers for small stores | 2026-11-16 | Sofia Marino | Quality | Swap the standard printer for a quieter model in small stores | Standard printer noise complaints in two small pilot stores | Like-for-like hardware swap | 0 | 1200 | Low | Approved | 2026-11-23 | David Osei (programme board) | Not started | Yes | Swap scheduled with the January maintenance visit |
| CR-010 | Launch on a weekend to avoid weekday disruption | 2026-11-02 | Jonas Weber | Schedule | Move national launch to a Saturday | Weekday launch would disrupt peak trading hours | Same scope; weekend support cover needed | -3 | 15000 | Medium | Rejected | 2026-11-09 | David Osei (programme board) | N/A | No | Support cover cost outweighed the benefit |

Statuses: `Proposed` · `Under review` · `Approved` · `Rejected` · `Deferred` · `Implemented`.
Sign convention: positive `impact_days`/`impact_cost` add time or cost; negative values save them.
The CSV version (`change-request.csv`) is the one the checker validates; the Excel workbook
(`change-request-template.xlsx`) is the same log with a dashboard, dropdowns and alerts.
