#!/usr/bin/env python3
"""
Generates the fictional dataset used in this repo.

Company: Rowan, an invented reporting software company.
Everything here is synthetic. The random seed is fixed, so anyone who runs
this script gets the exact same files.

Usage:
  python generate_data.py
"""

import csv
import random
from pathlib import Path

random.seed(2026)
DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)

QUARTERS = ["2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
SEGMENTS = ["small", "mid-market", "enterprise"]
INDUSTRIES = ["healthcare", "nonprofit", "financial services", "education", "logistics", "technology"]


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


# ------------------------------------------------------------ accounts
# One row per customer account that came up for renewal.
accounts = []
for i in range(1, 241):
    seg = random.choices(SEGMENTS, weights=[5, 3, 2])[0]
    webinars = random.choices([0, 1, 2, 3, 4, 6], weights=[30, 20, 18, 14, 10, 8])[0]
    community_min = int(random.expovariate(1 / 45)) if random.random() < 0.65 else 0
    certified = random.random() < (0.15 if seg == "small" else 0.35 if seg == "mid-market" else 0.55)
    advocate = random.random() < 0.18 + 0.05 * webinars
    survey = random.choice([None, None] + list(range(3, 11)))

    engagement = (
        min(webinars, 4) * 0.6
        + min(community_min, 120) / 60
        + (1.2 if certified else 0)
        + (1.5 if advocate else 0)
    )
    p_renew = clamp(0.55 + engagement * 0.09, 0.4, 0.97)
    if webinars == 0 and community_min == 0 and not certified and not advocate:
        p_renew = 0.35  # no engagement anywhere
    renewed = random.random() < p_renew
    term = (24 if random.random() < 0.25 + engagement * 0.06 else 12) if renewed else 0

    accounts.append({
        "account_id": f"R{i:03d}",
        "segment": seg,
        "industry": random.choice(INDUSTRIES),
        "renewal_quarter": random.choice(QUARTERS[2:]),
        "arr": random.choice({"small": [6000, 9000, 12000], "mid-market": [25000, 40000, 60000],
                              "enterprise": [90000, 140000, 220000]}[seg]),
        "webinars_attended": webinars,
        "community_minutes_90d": community_min,
        "certified_admin": "yes" if certified else "no",
        "advocate": "yes" if advocate else "no",
        "survey_score": "" if survey is None else survey,
        "renewed": "yes" if renewed else "no",
        "renewal_term_months": term,
    })

with open(DATA / "accounts.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(accounts[0].keys()))
    w.writeheader()
    w.writerows(accounts)

# ------------------------------------------------------------ new business deals
deals = []
for i in range(1, 181):
    q = random.choice(QUARTERS)
    seg = random.choices(SEGMENTS, weights=[4, 4, 2])[0]
    reference = random.random() < 0.35
    story_shared = random.random() < 0.5
    trial_min = int(random.expovariate(1 / 50)) if random.random() < 0.6 else 0
    won = random.random() < (0.30 + (0.12 if reference else 0) + (0.06 if story_shared else 0)
                             + min(trial_min, 90) / 900)
    base_discount = random.uniform(8, 22)
    discount = base_discount - (4 if reference else 0) - (3 if trial_min >= 60 else 0)
    term = 24 if random.random() < 0.2 + (0.15 if reference else 0) + (0.1 if trial_min >= 60 else 0) else 12
    days = int(random.gauss(78, 18) - (12 if reference else 0) - (5 if story_shared else 0))
    deals.append({
        "deal_id": f"D{i:03d}",
        "quarter": q,
        "segment": seg,
        "amount": random.choice({"small": [8000, 12000], "mid-market": [30000, 50000],
                                 "enterprise": [100000, 160000]}[seg]),
        "reference_call": "yes" if reference else "no",
        "customer_story_shared": "yes" if story_shared else "no",
        "community_trial_minutes": trial_min,
        "outcome": "won" if won else "lost",
        "discount_pct": round(clamp(discount, 0, 30), 1) if won else "",
        "term_months": term if won else "",
        "days_to_close": clamp(days, 25, 160),
    })

with open(DATA / "deals.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(deals[0].keys()))
    w.writeheader()
    w.writerows(deals)

# ------------------------------------------------------------ program activity log
activity = []
for qi, q in enumerate(QUARTERS):
    growth = 1 + qi * 0.12
    requests = int(random.gauss(22, 3) * growth)
    fulfilled = int(requests * clamp(random.gauss(0.68 + qi * 0.02, 0.03), 0.5, 0.92))
    activity.append({
        "quarter": q,
        "reference_requests": requests,
        "references_fulfilled": fulfilled,
        "avg_reference_cycle_days": round(clamp(random.gauss(5.5 - qi * 0.45, 0.4), 1.2, 7), 1),
        "active_advocates": int(60 * growth ** 1.6),
        "stories_published": random.randint(2, 4) + qi // 3,
        "reviews_collected": int(random.gauss(14, 3) * growth),
        "survey_responses": int(random.gauss(90, 12) * growth),
        "webinar_attendees": int(random.gauss(180, 25) * growth),
    })

with open(DATA / "program_activity.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(activity[0].keys()))
    w.writeheader()
    w.writerows(activity)

print(f"Wrote {len(accounts)} accounts, {len(deals)} deals, {len(activity)} quarters to {DATA}/")
