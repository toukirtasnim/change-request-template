# Change control workshop — 30 minutes

Goal: leave with every change your project has already absorbed written down,
priced, and either approved by a named person or visibly waiting for one —
instead of a baseline nobody can explain.

## Before (5 min prep)

- Open `change-request-template.xlsx` (or copy `change-request.csv`) into a
  shared place your team already opens.
- Bring the current plan/baseline and the last steering meeting notes.
- Optional: know your total budget and contingency, so the Dashboard can show
  what share of each the approved + implemented changes have consumed.

## Session script

1. **Why (5 min).** Ask: "What is in the plan today that was not in the
   original baseline — and who approved it?" Every change nobody can attribute
   is the cost of no log.
2. **Backfill (12 min).** Log the changes already absorbed: one row each, with
   who raised it, why, and the honest impact in days and cost (negative if it
   saved time or money). If an absorbed change was never approved, log it as
   `Proposed` — do not backdate an approval. That row is your first finding.
3. **Decide the pending pile (8 min).** Sort by `date_raised`. For each pending
   request older than two weeks: approve it (name the approver, quantify the
   impact, update the baseline), reject it, defer it with a date to revisit,
   or close it. "Still thinking" is how pending piles grow.
4. **Check (5 min).** Run
   `python3 change_request_check.py change-request.csv --budget <total> --contingency <amount>`
   together (export the Change Log sheet to CSV first if you use Excel).
   Fix what it names. Agree who owns the log and the rule that keeps it alive:
   no work starts on a change before its row says `Approved`.

## Rules that keep it alive

- One row per change request, raised before the work starts, not after.
- An approval needs a named approver, a decision date, and a quantified
  impact — `0` is a valid impact, blank is not.
- Only `Approved`/`Implemented` rows move the baseline. Rejected and deferred
  rows stay on record so the same request is not re-argued next month.
- Review pending requests weekly; anything waiting more than 14 days gets a
  decision, a deferral, or a closure.
- Watch the contingency tile: when approved + implemented changes pass
  roughly two-thirds of contingency, tighten who may approve what.
