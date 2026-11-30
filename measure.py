#!/usr/bin/env python3
"""
Customer Marketing Measurement

Builds a three-level impact report for a customer marketing and advocacy
program from three CSV exports:

  Level 1, Activity:  what the program did (counts, for the team)
  Level 2, Trends:    whether it's getting better or drifting (for managers)
  Level 3, Impact:    what it's worth in revenue terms (for executives)

Level 3 compares engaged and unengaged customers, and deals with and without
customer proof. These are correlations. The report says so on every line,
because overclaiming is the fastest way to lose a CFO's trust.

Usage:
  python measure.py
  python measure.py --data data --out output/impact_report.md

Standard library only. No installs needed.
"""

import argparse
import csv
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).parent


# ------------------------------------------------------------ loading

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def yes(v):
    return str(v).strip().lower() == "yes"


def num(v, default=0.0):
    v = str(v).strip()
    return float(v) if v else default


def pct(part, whole):
    return 100 * part / whole if whole else 0.0


def mean(values):
    values = list(values)
    return statistics.mean(values) if values else 0.0


def money(x):
    return f"${x:,.0f}"


# ------------------------------------------------------------ level 1

def level_1(activity):
    latest = activity[-1]
    req, ful = int(latest["reference_requests"]), int(latest["references_fulfilled"])
    return {
        "quarter": latest["quarter"],
        "rows": [
            ("Reference requests", req),
            ("References fulfilled", f"{ful} ({pct(ful, req):.0f}% fill rate)"),
            ("Average reference cycle time", f"{latest['avg_reference_cycle_days']} days"),
            ("Active advocates", latest["active_advocates"]),
            ("Customer stories published", latest["stories_published"]),
            ("Reviews collected", latest["reviews_collected"]),
            ("Survey responses", latest["survey_responses"]),
            ("Webinar attendees", latest["webinar_attendees"]),
        ],
    }


# ------------------------------------------------------------ level 2

def level_2(activity):
    rows, fills = [], []
    for a in activity:
        fill = pct(int(a["references_fulfilled"]), int(a["reference_requests"]))
        fills.append(fill)
        rows.append((a["quarter"], f"{fill:.0f}%", a["avg_reference_cycle_days"], a["active_advocates"],
                     a["reviews_collected"]))

    first, last = activity[0], activity[-1]
    adv_growth = pct(int(last["active_advocates"]) - int(first["active_advocates"]), int(first["active_advocates"]))
    cycle_change = float(last["avg_reference_cycle_days"]) - float(first["avg_reference_cycle_days"])

    cycles = [float(a["avg_reference_cycle_days"]) for a in activity]
    advocates = [int(a["active_advocates"]) for a in activity]
    drift = []
    for i in range(2, len(activity)):
        q = activity[i]["quarter"]
        if fills[i] < fills[i - 1] < fills[i - 2]:
            drift.append(f"Fill rate fell two quarters in a row, ending {q}")
        if cycles[i] > cycles[i - 1] > cycles[i - 2]:
            drift.append(f"Reference cycle time rose two quarters in a row, ending {q}")
        if advocates[i] < advocates[i - 1] < advocates[i - 2]:
            drift.append(f"Active advocates fell two quarters in a row, ending {q}")
    return {
        "rows": rows,
        "headline": [
            f"Active advocates grew {adv_growth:.0f}% from {first['quarter']} to {last['quarter']}",
            f"Reference cycle time changed by {cycle_change:+.1f} days over the same period",
            f"Fill rate moved from {fills[0]:.0f}% to {fills[-1]:.0f}%",
        ],
        "drift": drift or ["No drift: fill rate, cycle time and advocate count didn't worsen two quarters in a row"],
    }


# ------------------------------------------------------------ level 3

def engaged(acct):
    return (num(acct["webinars_attended"]) > 0 or num(acct["community_minutes_90d"]) > 0
            or yes(acct["certified_admin"]) or yes(acct["advocate"]))


def renewal_stats(group):
    n = len(group)
    renewed = [a for a in group if yes(a["renewed"])]
    arr_total = sum(num(a["arr"]) for a in group)
    arr_kept = sum(num(a["arr"]) for a in renewed)
    long_term = [a for a in renewed if num(a["renewal_term_months"]) >= 24]
    return {
        "n": n,
        "renewal_rate": pct(len(renewed), n),
        "arr_retained": pct(arr_kept, arr_total),
        "two_year_share": pct(len(long_term), len(renewed)),
    }


def deal_stats(group):
    won = [d for d in group if d["outcome"] == "won"]
    return {
        "n": len(group),
        "win_rate": pct(len(won), len(group)),
        "discount": mean(num(d["discount_pct"]) for d in won),
        "days": mean(num(d["days_to_close"]) for d in won),
        "two_year_share": pct(sum(1 for d in won if num(d["term_months"]) >= 24), len(won)),
    }


def level_3(accounts, deals):
    eng = renewal_stats([a for a in accounts if engaged(a)])
    unen = renewal_stats([a for a in accounts if not engaged(a)])
    cert = renewal_stats([a for a in accounts if yes(a["certified_admin"])])
    nocert = renewal_stats([a for a in accounts if not yes(a["certified_admin"])])

    ref = deal_stats([d for d in deals if yes(d["reference_call"])])
    noref = deal_stats([d for d in deals if not yes(d["reference_call"])])
    trial = deal_stats([d for d in deals if num(d["community_trial_minutes"]) >= 60])
    notrial = deal_stats([d for d in deals if num(d["community_trial_minutes"]) < 60])

    won = [d for d in deals if d["outcome"] == "won"]
    influenced = [d for d in won if yes(d["reference_call"]) or yes(d["customer_story_shared"])]
    won_total = sum(num(d["amount"]) for d in won)
    infl_total = sum(num(d["amount"]) for d in influenced)

    return {
        "retention": [
            ("Engaged customers*", eng),
            ("Not engaged anywhere", unen),
            ("Has a certified admin", cert),
            ("No certified admin", nocert),
        ],
        "deals": [
            ("Reference call in the deal", ref),
            ("No reference call", noref),
            ("Prospect spent 60+ min in community trial", trial),
            ("Under 60 min in community trial", notrial),
        ],
        "influenced": {
            "won_total": won_total,
            "influenced_total": infl_total,
            "share": pct(infl_total, won_total),
            "count": len(influenced),
            "won_count": len(won),
        },
        "headlines": [
            f"Engaged customers renewed at {eng['renewal_rate']:.0f}%, compared with {unen['renewal_rate']:.0f}% "
            f"for customers with no engagement in any channel.",
            f"Won deals that included a reference call closed with about {noref['discount'] - ref['discount']:.0f} "
            f"fewer points of discount and {noref['days'] - ref['days']:.0f} fewer days to close.",
            f"Deals touched by customer proof made up {pct(infl_total, won_total):.0f}% of new bookings "
            f"({money(infl_total)} of {money(won_total)}).",
        ],
    }


# ------------------------------------------------------------ report

def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def build_report(l1, l2, l3):
    r = l3
    lines = [
        "# Customer marketing impact report",
        "",
        "> Generated from fictional data for Rowan, an invented company.",
        "",
        "## Level 3 · Impact (for executives)",
        "",
        "**Headlines**",
        "",
    ]
    lines += [f"- {h}" for h in r["headlines"]]
    lines += [
        "",
        "These are correlations. Engaged customers may renew for many reasons. What the data supports is: "
        "*when these conditions are present, these outcomes tend to follow.*",
        "",
        "**Retention by engagement**",
        "",
        table(["Group", "Accounts", "Renewal rate", "ARR retained", "Renewed for 2 years"],
              [(g, s["n"], f"{s['renewal_rate']:.0f}%", f"{s['arr_retained']:.0f}%", f"{s['two_year_share']:.0f}%")
               for g, s in r["retention"]]),
        "",
        "*Engaged means at least one of: attended a webinar, active in the community, has a certified admin, "
        "or is an advocate.",
        "",
        "**New business by customer proof**",
        "",
        table(["Group", "Deals", "Win rate", "Avg discount (won)", "Avg days to close (won)", "2-year terms (won)"],
              [(g, s["n"], f"{s['win_rate']:.0f}%", f"{s['discount']:.1f}%", f"{s['days']:.0f}",
                f"{s['two_year_share']:.0f}%") for g, s in r["deals"]]),
        "",
        f"**Advocacy-influenced bookings:** {r['influenced']['count']} of {r['influenced']['won_count']} won deals "
        f"included a reference call or a shared customer story, worth {money(r['influenced']['influenced_total'])} "
        f"({r['influenced']['share']:.0f}% of new bookings).",
        "",
        "## Level 2 · Trends (for managers)",
        "",
    ]
    lines += [f"- {h}" for h in l2["headline"]]
    lines += ["", "**Drift check**", ""] + [f"- {d}" for d in l2["drift"]]
    lines += [
        "",
        table(["Quarter", "Fill rate", "Cycle days", "Active advocates", "Reviews"], l2["rows"]),
        "",
        f"## Level 1 · Activity (for the team), {l1['quarter']}",
        "",
        table(["Metric", "This quarter"], l1["rows"]),
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Build a three-level customer marketing impact report.")
    p.add_argument("--data", default=str(HERE / "data"))
    p.add_argument("--out", default=str(HERE / "output" / "impact_report.md"))
    args = p.parse_args(argv)

    d = Path(args.data)
    activity = read_csv(d / "program_activity.csv")
    accounts = read_csv(d / "accounts.csv")
    deals = read_csv(d / "deals.csv")

    report = build_report(level_1(activity), level_2(activity), level_3(accounts, deals))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nSaved to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
