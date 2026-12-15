#!/usr/bin/env python3
"""Validate a change request log CSV.

Catches the failures that let unapproved changes reach the baseline:
approved changes with no approver or no quantified impact, rejected or
deferred changes that updated the baseline anyway, work started before
approval, and pending requests ageing undecided. Also totals the baseline
impact of approved + implemented changes only. Offline, standard library
only, read-only unless --report is given. The approval rate is
(approved + implemented) / (approved + implemented + rejected).
"""
import argparse
import csv
import json
import math
import re
import sys
from datetime import date

REQUIRED_COLUMNS = [
    "cr_id", "title", "date_raised", "raised_by", "category", "description",
    "reason", "impact_scope", "impact_days", "impact_cost", "priority",
    "status", "decision_date", "approved_by", "implementation_status",
    "baseline_updated", "notes",
]
CATEGORIES = {"Scope", "Schedule", "Budget", "Quality", "Resource"}
PRIORITIES = {"Low", "Medium", "High", "Critical"}
STATUSES = {"Proposed", "Under review", "Approved", "Rejected",
            "Deferred", "Implemented"}
PENDING = {"Proposed", "Under review"}
APPROVED = {"Approved", "Implemented"}  # both count toward the baseline
IMPLEMENTATION_STATUSES = {"Not started", "In progress", "Done",
                           "Blocked", "N/A"}
DEFAULT_AGING_DAYS = 14
ID_PATTERN = re.compile(r"CR-\d{3,}")


def parse_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def parse_number(value):
    """Return float(value), or None if blank/not a finite number."""
    text = (value or "").strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def canonical(value, allowed):
    """Case-insensitive match against an enum; return canonical or None."""
    text = " ".join((value or "").split())
    for option in allowed:
        if text.lower() == option.lower():
            return option
    return None


def fmt_number(number):
    if number == int(number):
        return f"{int(number):,}"
    return f"{number:,.2f}".rstrip("0").rstrip(".")


def fmt_signed(number):
    sign = "+" if number > 0 else ""
    return sign + fmt_number(number)


def check(rows, today, aging_days=DEFAULT_AGING_DAYS):
    """Return (errors, warnings, summary) for parsed CSV rows (list of dicts)."""
    errors, warnings = [], []
    counts = {status: 0 for status in sorted(STATUSES)}
    ids, titles = {}, {}
    baseline_days = baseline_cost = 0.0
    oldest_pending = None  # (age_days, cr_id)

    for index, row in enumerate(rows):
        line = row.get("_line", index + 2)
        get = lambda name: (row.get(name) or "").strip()
        cr_id = get("cr_id")
        label = cr_id or f"row {line}"

        if not cr_id:
            errors.append(f"row {line}: missing cr_id")
        elif not ID_PATTERN.fullmatch(cr_id):
            errors.append(f"{label}: cr_id '{cr_id}' is not well-formed "
                          "(use CR-001, CR-002, ...)")
        elif cr_id in ids:
            errors.append(f"{cr_id}: duplicate cr_id (first on row {ids[cr_id]})")
        else:
            ids[cr_id] = line

        title = get("title")
        if not title:
            errors.append(f"{label}: missing title")
        else:
            key = " ".join(title.lower().split())
            if key in titles and titles[key] != cr_id:
                warnings.append(f"{label}: same title as {titles[key]} "
                                "-- duplicate request, or raise one and "
                                "close the other?")
            titles.setdefault(key, cr_id)

        for field, hint in (("raised_by", "who asked for this change?"),
                            ("description", "what exactly would change?"),
                            ("reason", "why is this change needed?")):
            if not get(field):
                errors.append(f"{label}: missing {field} -- {hint}")
        if not get("impact_scope"):
            warnings.append(f"{label}: no impact_scope -- say what the "
                            "change touches, even if it is 'no scope change'")

        category = canonical(get("category"), CATEGORIES)
        if category is None:
            errors.append(f"{label}: invalid category '{get('category')}' "
                          f"(use one of: {', '.join(sorted(CATEGORIES))})")
        priority = canonical(get("priority"), PRIORITIES)
        if priority is None:
            errors.append(f"{label}: invalid priority '{get('priority')}' "
                          f"(use one of: {', '.join(sorted(PRIORITIES))})")
        status = canonical(get("status"), STATUSES)
        if status is None:
            errors.append(f"{label}: invalid status '{get('status')}' "
                          f"(use one of: {', '.join(sorted(STATUSES))})")
        else:
            counts[status] += 1
        implementation = canonical(get("implementation_status"),
                                   IMPLEMENTATION_STATUSES)
        if implementation is None:
            errors.append(
                f"{label}: invalid implementation_status "
                f"'{get('implementation_status')}' (use one of: "
                f"{', '.join(sorted(IMPLEMENTATION_STATUSES))})")
        baseline = canonical(get("baseline_updated"), {"Yes", "No"})
        if baseline is None:
            errors.append(f"{label}: invalid baseline_updated "
                          f"'{get('baseline_updated')}' (use Yes or No)")

        raw_raised = get("date_raised")
        raised = parse_date(raw_raised) if raw_raised else None
        if not raw_raised:
            errors.append(f"{label}: missing date_raised")
        elif raised is None:
            errors.append(f"{label}: invalid date_raised '{raw_raised}' "
                          "(use YYYY-MM-DD)")
        elif raised > today:
            warnings.append(f"{label}: date_raised {raw_raised} is in the future")

        raw_decision = get("decision_date")
        decision = parse_date(raw_decision) if raw_decision else None
        if raw_decision and decision is None:
            errors.append(f"{label}: invalid decision_date '{raw_decision}' "
                          "(use YYYY-MM-DD)")
        if decision and raised and decision < raised:
            errors.append(f"{label}: decision_date {raw_decision} is before "
                          f"date_raised {raw_raised}")
        if decision and decision > today:
            errors.append(f"{label}: decision_date {raw_decision} is in the "
                          f"future (as of {today.isoformat()})")

        impacts = {}
        for field in ("impact_days", "impact_cost"):
            raw = get(field)
            impacts[field] = parse_number(raw)
            if raw and impacts[field] is None:
                errors.append(f"{label}: {field} '{raw}' is not a number "
                              "(plain number, no commas or currency symbols; "
                              "negative means it saves days/cost)")

        approved_by = get("approved_by")
        if status in APPROVED:
            if not approved_by:
                errors.append(f"{label}: {status.lower()} change with no "
                              "approved_by -- an approval nobody signed is "
                              "not an approval")
            if not raw_decision:
                errors.append(f"{label}: {status.lower()} change with no "
                              "decision_date")
            if impacts["impact_days"] is None and impacts["impact_cost"] is None:
                errors.append(f"{label}: approved change with no quantified "
                              "impact -- fill impact_days and/or impact_cost "
                              "(0 is a valid answer, blank is not)")
            elif impacts["impact_days"] is None or impacts["impact_cost"] is None:
                missing = ("impact_days" if impacts["impact_days"] is None
                           else "impact_cost")
                warnings.append(f"{label}: {missing} is blank -- quantify "
                                "both so the baseline total is complete "
                                "(0 if there is truly no impact)")
            baseline_days += impacts["impact_days"] or 0.0
            baseline_cost += impacts["impact_cost"] or 0.0
            if baseline == "No" and status == "Approved":
                warnings.append(f"{label}: approved but baseline_updated is "
                                "No -- update the baseline or the plan and "
                                "the log disagree")
            if implementation == "Blocked":
                warnings.append(f"{label}: approved change is Blocked -- "
                                "escalate it or record why in notes")

        if status == "Implemented":
            if implementation != "Done":
                errors.append(f"{label}: status is Implemented but "
                              f"implementation_status is "
                              f"'{get('implementation_status')}' (use Done)")
            if baseline == "No":
                errors.append(f"{label}: implemented change with "
                              "baseline_updated No -- the baseline no longer "
                              "matches reality")
        if status == "Approved" and implementation == "Done":
            errors.append(f"{label}: implementation_status is Done but status "
                          "is Approved -- mark it Implemented")

        if status in ("Rejected", "Deferred"):
            if baseline == "Yes":
                errors.append(f"{label}: {status.lower()} change with "
                              "baseline_updated Yes -- only approved changes "
                              "may move the baseline")
            if implementation in ("In progress", "Done"):
                errors.append(f"{label}: {status.lower()} change but "
                              f"implementation_status is '{implementation}'")
            if not raw_decision:
                warnings.append(f"{label}: {status.lower()} with no "
                                "decision_date -- record when it was decided")
            if not approved_by:
                warnings.append(f"{label}: {status.lower()} with no "
                                "approved_by -- record who decided")

        if status in PENDING:
            if baseline == "Yes":
                errors.append(f"{label}: {status.lower()} change with "
                              "baseline_updated Yes -- nothing moves the "
                              "baseline before approval")
            if implementation in ("In progress", "Done"):
                errors.append(f"{label}: {status.lower()} change but "
                              f"implementation_status is '{implementation}' "
                              "-- work started before approval")
            if raw_decision or approved_by:
                errors.append(f"{label}: {status.lower()} change already has "
                              "a decision_date/approved_by -- if it was "
                              "decided, set the status to match")
            if raised and raised <= today:
                age = (today - raised).days
                if oldest_pending is None or age > oldest_pending[0]:
                    oldest_pending = (age, cr_id or label)
                if age > aging_days:
                    warnings.append(f"{label}: pending {age} days (raised "
                                    f"{raw_raised}) -- decide it, defer it, "
                                    "or close it")
            if priority == "Critical":
                warnings.append(f"{label}: Critical priority still "
                                f"{status.lower()} -- escalate for a decision")

    approved_total = counts["Approved"] + counts["Implemented"]
    decided = approved_total + counts["Rejected"]
    summary = {
        "total": len(rows),
        "counts": counts,
        "pending": counts["Proposed"] + counts["Under review"],
        "approved": approved_total,
        "baseline_days": baseline_days,
        "baseline_cost": baseline_cost,
        "approval_rate": (approved_total / decided) if decided else None,
        "oldest_pending_days": oldest_pending[0] if oldest_pending else None,
        "oldest_pending_id": oldest_pending[1] if oldest_pending else None,
    }
    return errors, warnings, summary


def load_rows(path):
    """Return (rows, load_warnings, problem). problem -> exit 2."""
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return None, [], "file is empty -- no header row"
        columns = [(name or "").strip() for name in reader.fieldnames]
        if not any(columns):
            return None, [], "file is empty -- no header row"
        duplicates = sorted({c for c in columns if c and columns.count(c) > 1})
        if duplicates:
            return None, [], f"duplicate column(s): {', '.join(duplicates)}"
        missing = [c for c in REQUIRED_COLUMNS if c not in columns]
        if missing:
            return None, [], f"missing column(s): {', '.join(missing)}"
        warnings = []
        extra = [c for c in columns if c and c not in REQUIRED_COLUMNS]
        if extra:
            warnings.append(f"ignoring unknown column(s): {', '.join(extra)}")
        rows = []
        try:
            for line, raw in enumerate(reader, start=2):
                if raw.get(None):
                    return None, [], (f"row {line}: more fields than the "
                                      "header -- check for an unquoted comma")
                row = {(k or "").strip(): (v or "")
                       for k, v in raw.items() if k and k.strip()}
                if any(value.strip() for value in row.values()):
                    row["_line"] = line
                    rows.append(row)
        except csv.Error as exc:
            return None, [], f"cannot parse CSV: {exc}"
        if not rows:
            return None, [], "no change request rows -- the log is blank"
        return rows, warnings, None


def budget_lines(summary, budget, contingency):
    lines = []
    cost = summary["baseline_cost"]
    if budget is not None:
        lines.append(f"Approved + implemented cost is "
                     f"{cost / budget * 100:.1f}% of the "
                     f"{fmt_number(budget)} budget")
    if contingency is not None:
        lines.append(f"Approved + implemented cost is "
                     f"{cost / contingency * 100:.1f}% of "
                     f"the {fmt_number(contingency)} contingency")
    return lines


def render_report(rows, errors, warnings, summary, today, budget, contingency):
    counts = summary["counts"]
    lines = [
        "# Change request report",
        "",
        f"Checked {summary['total']} change request(s) on "
        f"{today.isoformat()}: "
        + ", ".join(f"{counts[s]} {s.lower()}" for s in
                    ("Proposed", "Under review", "Approved", "Implemented",
                     "Rejected", "Deferred")) + ".",
        "",
        "## Baseline impact (approved + implemented only)",
        "",
        f"- Schedule: {fmt_signed(summary['baseline_days'])} day(s)",
        f"- Cost: {fmt_signed(summary['baseline_cost'])}",
    ]
    if summary["approval_rate"] is not None:
        lines.append(f"- Approval rate: "
                     f"{summary['approval_rate'] * 100:.1f}% "
                     "((approved + implemented) / (approved + "
                     "implemented + rejected); deferred and pending "
                     "excluded)")
    lines += [f"- {line}" for line in budget_lines(summary, budget, contingency)]
    if summary["oldest_pending_id"]:
        lines.append(f"- Oldest pending: {summary['oldest_pending_id']} "
                     f"({summary['oldest_pending_days']} day(s) waiting)")
    lines += ["", "## Needs attention", ""]
    if errors:
        lines += [f"- ERROR: {error}" for error in errors]
    if warnings:
        lines += [f"- Warning: {warning}" for warning in warnings]
    if not errors and not warnings:
        lines.append("- Nothing. Every approved change has an approver, a "
                     "decision date and a quantified impact.")
    lines += ["", "## Approved + implemented changes in the baseline", ""]
    approved = [r for r in rows
                if canonical(r.get("status"), STATUSES) in APPROVED]
    if approved:
        for row in approved:
            get = lambda name: (row.get(name) or "").strip()
            lines.append(
                f"- {get('cr_id')}: {get('title')} "
                f"({fmt_signed(parse_number(get('impact_days')) or 0)} days, "
                f"{fmt_signed(parse_number(get('impact_cost')) or 0)} cost, "
                f"approved by {get('approved_by') or 'nobody recorded'}, "
                f"{get('decision_date') or 'no decision date'})")
    else:
        lines.append("- None.")
    lines += ["", "## Pending decisions", ""]
    pending = [r for r in rows
               if canonical(r.get("status"), STATUSES) in PENDING]
    if pending:
        for row in pending:
            get = lambda name: (row.get(name) or "").strip()
            raised = parse_date(get("date_raised"))
            age = f"{(today - raised).days} day(s) waiting" if raised else "age unknown"
            lines.append(f"- {get('cr_id')}: {get('title')} "
                         f"({get('status')}, raised {get('date_raised')}, {age})")
    else:
        lines.append("- None.")
    return "\n".join(lines) + "\n"


def positive_amount(text):
    value = parse_number(text)
    if value is None or value <= 0:
        raise argparse.ArgumentTypeError(
            f"'{text}' is not a positive number")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate a change request log CSV: approvals with a "
                    "named approver, quantified impact, an honest baseline, "
                    "and no pending request left ageing. Approval rate = "
                    "(approved + implemented) / (approved + implemented + "
                    "rejected); deferred and pending are excluded.")
    parser.add_argument("path", help="change request log CSV to check")
    parser.add_argument("--json", action="store_true",
                        help="machine-readable output")
    parser.add_argument("--report", metavar="PATH",
                        help="also write a meeting-ready Markdown report to PATH")
    parser.add_argument("--strict", action="store_true",
                        help="treat warnings as failures (exit 1)")
    parser.add_argument("--today", "--as-of", dest="today",
                        metavar="YYYY-MM-DD",
                        help="pin 'today' for ageing/future checks (testing, CI)")
    parser.add_argument("--aging-days", type=int, default=DEFAULT_AGING_DAYS,
                        metavar="N",
                        help="flag pending requests older than N days "
                             f"(default {DEFAULT_AGING_DAYS})")
    parser.add_argument("--budget", type=positive_amount, metavar="AMOUNT",
                        help="total budget; report approved + implemented cost "
                             "as %% of it")
    parser.add_argument("--contingency", type=positive_amount, metavar="AMOUNT",
                        help="contingency amount; report approved + implemented "
                             "cost as "
                             "%% of it")
    args = parser.parse_args(argv)

    if args.aging_days < 0:
        print("error: --aging-days cannot be negative", file=sys.stderr)
        return 2
    today = date.today()
    if args.today:
        today = parse_date(args.today)
        if today is None:
            print(f"error: --today '{args.today}' is not YYYY-MM-DD",
                  file=sys.stderr)
            return 2

    try:
        rows, load_warnings, problem = load_rows(args.path)
    except FileNotFoundError:
        print(f"error: file not found: {args.path}", file=sys.stderr)
        return 2
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2
    if problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2

    errors, warnings, summary = check(rows, today, args.aging_days)
    warnings = load_warnings + warnings
    ready = not errors and not (args.strict and warnings)

    if args.report:
        try:
            with open(args.report, "w", encoding="utf-8") as handle:
                handle.write(render_report(rows, errors, warnings, summary,
                                           today, args.budget,
                                           args.contingency))
        except OSError as exc:
            print(f"error: cannot write report {args.report}: {exc}",
                  file=sys.stderr)
            return 2

    if args.json:
        payload = {
            "ready": ready,
            "as_of": today.isoformat(),
            "total": summary["total"],
            "counts": summary["counts"],
            "pending": summary["pending"],
            "approved": summary["approved"],
            "baseline_days": summary["baseline_days"],
            "baseline_cost": summary["baseline_cost"],
            "approval_rate": summary["approval_rate"],
            "oldest_pending_days": summary["oldest_pending_days"],
            "oldest_pending_id": summary["oldest_pending_id"],
            "errors": errors,
            "warnings": warnings,
        }
        if args.budget is not None:
            payload["budget"] = args.budget
            payload["budget_percent_consumed"] = \
                summary["baseline_cost"] / args.budget * 100
        if args.contingency is not None:
            payload["contingency"] = args.contingency
            payload["contingency_percent_consumed"] = \
                summary["baseline_cost"] / args.contingency * 100
        print(json.dumps(payload, indent=2))
    else:
        counts = summary["counts"]
        print(f"{'READY' if ready else 'NOT READY'}: {summary['total']} "
              f"change request(s) -- {summary['pending']} pending, "
              f"{counts['Approved']} approved, {counts['Implemented']} "
              f"implemented, {counts['Rejected']} rejected, "
              f"{counts['Deferred']} deferred")
        print(f"  Baseline impact (approved + implemented): "
              f"{fmt_signed(summary['baseline_days'])} day(s), "
              f"{fmt_signed(summary['baseline_cost'])} cost")
        for line in budget_lines(summary, args.budget, args.contingency):
            print(f"  {line}")
        for error in errors:
            print(f"  ERROR: {error}")
        for warning in warnings:
            print(f"  Warning: {warning}")
        if ready and not warnings:
            print("  Every approved change has an approver, a decision date "
                  "and a quantified impact.")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
