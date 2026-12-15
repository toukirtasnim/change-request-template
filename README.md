# Change Request Template

![Change request template: proposed, approved, implemented and rejected changes, each with a named approver and a quantified baseline impact](assets/change-request.svg)

[![tests](https://github.com/toukirtasnim/change-request-template/actions/workflows/test.yml/badge.svg)](https://github.com/toukirtasnim/change-request-template/actions/workflows/test.yml)

A free change request template in Excel (.xlsx) and CSV for project managers
and PMOs: log scope, cost and schedule impact, approvals and baseline totals,
with a checker that catches approved changes with no approver before they
reach the baseline. No sign-up.

**Before:** "Who approved this?" Silence — but the work is already done, the
baseline has quietly moved, and nobody can price what changed.
**After:** one row per request, and one command names every approval nobody
signed, every rejected change that moved the baseline anyway, and the true
approved-only impact: in the worked example, **+10 days and +32,700 cost**.

## Excel workbook — start here

Open `change-request-template.xlsx`. It has four sheets:

| Sheet | What it does |
|---|---|
| **Dashboard** | Live KPI tiles (total, pending, oldest pending age, approved + implemented, net approved + implemented cost and days, approval rate, rejected + deferred), budget/contingency consumption, by-status and by-category charts, and a needs-attention table — all formulas over the log, recalculated on every edit |
| **Change Log** | The log itself, pre-filled with the fictional worked example and formatted for 100 rows. Category, priority, status, implementation status and baseline are dropdowns; dates and impacts are validated; age and attention columns calculate themselves |
| **Change Request Form** | A one-page form for a single request, with the same dropdowns and an approval signature block — print it or send it to whoever is asking for the change |
| **Instructions** | Two-minute guide: statuses, the sign convention, what turns red and why, how to export for the full check |

Colour does the chasing: a pending request older than 14 days turns the whole
row red, an approved change with no approver turns it a deeper red, statuses
are colour-coded, and the Dashboard needs-attention counts turn red above
zero. Filters are on, headers are frozen, and the Dashboard prints landscape
on one page for the steering meeting.

## Quickstart (one command)

```sh
sh examples/demo.sh
```

That runs the checker on a clean log (READY) and a deliberately broken one
(NOT READY, every problem named). To check your own log:

```sh
cp change-request.csv my-change-requests.csv   # edit it, then:
python3 change_request_check.py my-change-requests.csv --budget 500000 --contingency 50000
```

Python 3 standard library only. No install, nothing uploaded, and read-only unless you ask for `--report`.
Using the workbook instead? Export the Change Log sheet (columns A:Q) to CSV
— the header names already match — and run the same command on the export.

Clean example output (byte-true, `--today 2026-12-12 --budget 500000
--contingency 50000`):

```text
READY: 10 change request(s) -- 2 pending, 2 approved, 3 implemented, 2 rejected, 1 deferred
  Baseline impact (approved + implemented): +10 day(s), +32,700 cost
  Approved + implemented cost is 6.5% of the 500,000 budget
  Approved + implemented cost is 65.4% of the 50,000 contingency
  Every approved change has an approver, a decision date and a quantified impact.
```

Broken example output (first lines; the full run names 20 errors and
3 warnings):

```text
NOT READY: 8 change request(s) -- 2 pending, 2 approved, 1 implemented, 1 rejected, 1 deferred
  Baseline impact (approved + implemented): +2 day(s), +20,000 cost
  ERROR: CR-001: approved change with no approved_by -- an approval nobody signed is not an approval
  ERROR: CR-001: approved change with no decision_date
  ERROR: CR-001: approved change with no quantified impact -- fill impact_days and/or impact_cost (0 is a valid answer, blank is not)
```

## Make it yours

1. Open `change-request-template.xlsx` and replace the fictional example rows
   (or copy `change-request.csv` / `change-request.md` if your team lives in
   docs). The example is a fictional "Northstar Retail POS rollout" with
   10 requests: 2 pending, 2 approved, 3 implemented, 2 rejected, 1 deferred.
2. Raise each request **before** the work starts. One row per change, with
   the impact in days and cost — negative if the change saves time or money.
3. Never delete a row. Rejected and deferred requests stay on record so the
   same request is not re-argued next month.
4. Run the checker before your steering meeting, or in CI with `--strict`.
   Decide, defer or close anything pending more than 14 days.

## Field guide

| Column | What to write | Watch out for |
|---|---|---|
| `cr_id` | Stable reference, `CR-001`, `CR-002`, … | Reusing an ID after deleting a row |
| `title` | One line naming the change | Two rows with the same title (duplicate) |
| `date_raised` | When it was raised, `YYYY-MM-DD` | Backdating to hide a late request |
| `raised_by` | The person asking for the change | "The business" — name who |
| `category` | `Scope`, `Schedule`, `Budget`, `Quality`, `Resource` | Free-text categories the dashboard can't count |
| `description` | What exactly would change | A solution with no problem stated |
| `reason` | Why the change is needed | Skipping it; approvers decide on the why |
| `impact_scope` | What the change touches | Blank — write "no scope change" if true |
| `impact_days` | Schedule impact; `+` adds, `−` saves, `0` is valid | Blank on an approved change |
| `impact_cost` | Cost impact, plain number, same sign rule | Commas or currency symbols (`12,000`, `$100`) |
| `priority` | `Low`, `Medium`, `High`, `Critical` | Everything marked Critical |
| `status` | `Proposed`, `Under review`, `Approved`, `Rejected`, `Deferred`, `Implemented` | Leaving decided items as `Proposed` |
| `decision_date` | When it was decided, `YYYY-MM-DD` | A date before `date_raised`, or in the future |
| `approved_by` | Who approved (or decided) — name + body | Blank on an approved change |
| `implementation_status` | `Not started`, `In progress`, `Done`, `Blocked`, `N/A` | `In progress` before approval |
| `baseline_updated` | `Yes` only once the plan reflects an approved change | `Yes` on a rejected/deferred/pending row |
| `notes` | Links, revisit dates, context | The only place the real story lives |

## What the checker verifies

Errors (exit 1): missing, duplicate or malformed `cr_id`; missing `title`,
`raised_by`, `description`, `reason` or `date_raised`; invalid category,
priority, status, implementation status, `baseline_updated`, date or impact
number; an Approved/Implemented change with no `approved_by`, no
`decision_date`, or no quantified impact (both `impact_days` and
`impact_cost` blank); `Implemented` that is not `Done` or not in the baseline;
work `Done` while still only Approved; a Rejected, Deferred or pending change
with `baseline_updated` = Yes; implementation started before approval; a
pending row that already carries a decision; `decision_date` before
`date_raised` or in the future.

Warnings (exit 1 only with `--strict`): pending more than 14 days
(`--aging-days` to change); duplicate titles; Critical priority still
pending; approved but baseline not yet updated; only one of days/cost
quantified; no `impact_scope`; rejected/deferred with no decision record;
blocked approved changes; `date_raised` in the future; unknown extra columns (ignored).

Baseline totals count **Approved + Implemented only** — pending, rejected and
deferred impacts never move the number. The approval rate is
(approved + implemented) ÷ (approved + implemented + rejected); deferred
and pending are excluded because they are not decisions yet.

| Option | What it does |
|---|---|
| `--json` | Machine-readable output: counts, baseline totals, approval rate, oldest pending, errors, warnings |
| `--report report.md` | Meeting-ready Markdown summary: baseline impact, needs-attention list, approved + implemented changes, pending decisions |
| `--strict` | Treat warnings as failures (exit 1) |
| `--today` / `--as-of YYYY-MM-DD` | Pin "today" for ageing and future-date checks (testing, CI) |
| `--aging-days N` | Flag pending requests older than N days (default 14) |
| `--budget AMOUNT` | Report approved + implemented cost as a % of the total budget |
| `--contingency AMOUNT` | Report approved + implemented cost as a % of contingency |

| Exit code | Meaning |
|---|---|
| 0 | Ready (warnings allowed unless `--strict`) |
| 1 | Errors found, or warnings under `--strict` |
| 2 | File missing, blank, unreadable, missing or duplicate column, a row with more fields than the header, or a bad option value |

## FAQ

**Is there a free change request template for Excel?**
Yes — `change-request-template.xlsx` is a proper automated workbook:
dashboard with charts, dropdowns, conditional formatting for overdue pending
requests and approvals with no approver, a one-page request form, and
formulas throughout. No sign-up, no email gate.

**What is a change request?**
A formal proposal to change a project's agreed baseline — its scope,
schedule or budget — with the impact assessed and a named approver deciding
before the work starts. This template is the log those requests live in.

**Change request vs change order vs issue log — what's the difference?**
A change *request* asks for approval and records the decision. A change
*order* is the instruction issued after approval, common in construction and
contracts, telling a supplier to do the changed work. An *issue log* tracks
problems that have already happened; a change request is about altering the
plan on purpose. Many projects keep an issue log and a change log side by
side — a recurring issue often becomes a change request.

**Who should approve a change request?**
Whoever owns the baseline it moves: small cost/schedule impacts can sit with
the project manager, larger ones with a steering board. The template does
not set your thresholds — it makes sure *somebody named* approved, on a
recorded date, with the impact quantified.

**What if a change has no cost or schedule impact?**
Write `0`. Zero is a quantified answer the checker accepts; blank means
"nobody assessed it" and fails on an approved change.

**How long should a change request stay pending?**
As short as your governance allows. The checker flags anything pending more
than 14 days by default (`--aging-days` to tune): decide it, defer it with a
revisit date, or close it.

**Can I run this in CI?**
Yes: `python3 change_request_check.py change-request.csv --strict` fails the
build on errors and warnings. A ready-made GitHub Actions workflow is in
`.github/workflows/test.yml`.

## Troubleshooting

| Message | Fix |
|---|---|
| `missing column(s): ...` | Your header row changed. Restore the 17 column names from `change-request.csv` (order can differ). Exporting from Excel? Export columns A:Q only. |
| `approved change with no approved_by` | Name who approved it in `approved_by`, or set the status back to `Proposed`/`Under review` if nobody has. |
| `approved change with no quantified impact` | Fill `impact_days` and/or `impact_cost`. Use `0` if there is truly no impact. |
| `impact_cost '12,000' is not a number` | Plain numbers only: `12000`. No commas, no currency symbols. Negative means it saves cost. |
| `rejected change with baseline_updated Yes` | Only approved changes move the baseline. Set it to `No`, or record the approval properly. |
| `pending 41 days (raised ...)` | Decide it, defer it with a revisit date in `notes`, or close it. Raise `--aging-days` only if your governance really is slower. |
| `no change request rows -- the log is blank` | The file has only a header (like `examples/blank-change-request.csv`). Add rows, or check you pointed at the right file. |

## What this does NOT do

- It does not judge whether a change is *worth it* — only whether it was
  raised, priced, approved by a named person and reflected in the baseline.
- It is not a change-order or contract tool, and it does not route approvals
  or collect signatures (the form sheet has a signature block for paper).
- The checker reads CSV, not `.xlsx`: keep the workbook for the team, and
  export the Change Log (columns A:Q) to CSV when you want the full check set.
- Costs are currency-agnostic plain numbers in whatever unit your project
  uses; the template does not convert currencies or add tax.
- It does not sync with Jira, ServiceNow or your PMO tool; the log lives
  where you keep the file.

## More from this series

- [RAID log template](https://github.com/toukirtasnim/raid-log-template) — risks, assumptions, issues, dependencies.
- [Decision log template](https://github.com/toukirtasnim/decision-log-template) — what was decided, by whom, and what replaced it.
- [Stakeholder register template](https://github.com/toukirtasnim/stakeholder-register-template) — power/interest grid with engagement-gap checks.
- [RACI matrix template](https://github.com/toukirtasnim/raci-matrix-template) — who is responsible, accountable, consulted, informed.

A 30-minute session script for running change control with a team is in
[docs/change-control-workshop.md](docs/change-control-workshop.md).

## License

MIT. Use it, fork it, adapt it.
