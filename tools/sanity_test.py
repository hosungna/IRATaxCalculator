#!/usr/bin/env python3
"""Independent Python check of the IRA Tax Benefit Calculator math.

Mirrors the rules used by app/src/main/assets/index.html (2025/2026 federal
brackets, standard deductions, Traditional IRA limits, workplace-plan
phase-out worksheet, state flags) and compares a set of scenarios against the
values the app displays. Run:  python3 tools/sanity_test.py
"""
import math

RATES = [0.10, 0.12, 0.22, 0.24, 0.32, 0.35, 0.37]
YEARS = {
    2025: dict(limit=7000, catchup=1000,
               std=dict(single=15750, mfj=31500, hoh=23625, mfs=15750),
               br=dict(single=[11925, 48475, 103350, 197300, 250525, 626350],
                       mfj=[23850, 96950, 206700, 394600, 501050, 751600],
                       hoh=[17000, 64850, 103350, 197300, 250500, 626350],
                       mfs=[11925, 48475, 103350, 197300, 250525, 375800]),
               ph=dict(single=[79000, 89000], hoh=[79000, 89000], mfj=[126000, 146000],
                       mfs=[0, 10000], spouseMfj=[236000, 246000])),
    2026: dict(limit=7500, catchup=1100,
               std=dict(single=16100, mfj=32200, hoh=24150, mfs=16100),
               br=dict(single=[12400, 50400, 105700, 201775, 256225, 640600],
                       mfj=[24800, 100800, 211400, 403550, 512450, 768700],
                       hoh=[17700, 67450, 105700, 201750, 256200, 640600],
                       mfs=[12400, 50400, 105700, 201775, 256225, 384350]),
               ph=dict(single=[81000, 91000], hoh=[81000, 91000], mfj=[129000, 149000],
                       mfs=[0, 10000], spouseMfj=[242000, 252000])),
}
NO_TAX = {"Alaska", "Florida", "Nevada", "New Hampshire", "South Dakota", "Tennessee", "Texas", "Washington", "Wyoming"}
NO_DED = {"Massachusetts", "New Jersey", "Pennsylvania"}
STATE_RATE = {"California": 9.3, "Texas": 0, "New York": 6.0, "Illinois": 4.95,
              "Massachusetts": 5.0, "New Jersey": 6.37, "Pennsylvania": 3.07}


def fed_tax(taxable, bounds):
    if taxable <= 0:
        return 0.0
    tax, prev = 0.0, 0.0
    for i, r in enumerate(RATES):
        top = bounds[i] if i < len(bounds) else float("inf")
        band = min(taxable, top) - prev
        if band > 0:
            tax += band * r
        if taxable <= top:
            break
        prev = top
    return tax


def calc(year, agi, contrib, filing, cover, state, age50=False):
    T = YEARS[year]
    limit = T["limit"] + (T["catchup"] if age50 else 0)
    capped = min(contrib, limit)
    if cover == "me":
        phase = T["ph"][filing]
    elif cover == "spouse":
        phase = T["ph"]["spouseMfj"] if filing == "mfj" else (T["ph"]["mfs"] if filing == "mfs" else None)
    else:
        phase = None
    if phase is None or agi <= phase[0]:
        ded = capped
    elif agi >= phase[1]:
        ded = 0
    else:
        rl = math.ceil(limit * (phase[1] - agi) / (phase[1] - phase[0]) / 10) * 10
        if 0 < rl < 200:
            rl = 200
        ded = min(capped, rl)
    std = T["std"][filing]
    b = T["br"][filing]
    fed = fed_tax(max(0, agi - std), b) - fed_tax(max(0, agi - ded - std), b)
    st = 0.0 if (state in NO_TAX or state in NO_DED) else ded * STATE_RATE[state] / 100
    return dict(limit=limit, deductible=ded, fed=fed, state=st, total=fed + st)


# (name, year, agi, contrib, filing, cover, state, age50, expected (deductible, fed, state, total))
CASES = [
    ("Single $75k CA 2026", 2026, 75000, 7500, "single", "me", "California", False, (7500, 1650, 697.50, 2347.50)),
    ("MFJ $180k TX 2026 covered (fully phased out)", 2026, 180000, 7500, "mfj", "me", "Texas", False, (0, 0, 0, 0)),
    ("Single $86k NY 2026 in phase-out", 2026, 86000, 7500, "single", "me", "New York", False, (3750, 825, 225, 1050)),
    ("Single $75k CA 2026 age 50+ ($8,600)", 2026, 75000, 8600, "single", "me", "California", True, (8600, 1882, 799.80, 2681.80)),
    ("Single $75k CA 2025", 2025, 75000, 7000, "single", "me", "California", False, (7000, 1540, 651, 2191)),
    ("Single $75k MA 2026 (no state deduction)", 2026, 75000, 7500, "single", "me", "Massachusetts", False, (7500, 1650, 0, 1650)),
    ("Single $75k NJ 2026 (no state deduction)", 2026, 75000, 7500, "single", "me", "New Jersey", False, (7500, 1650, 0, 1650)),
    ("Single $75k PA 2026 (no state deduction)", 2026, 75000, 7500, "single", "me", "Pennsylvania", False, (7500, 1650, 0, 1650)),
    ("MFJ $260k IL 2026 spouse covered (phased out)", 2026, 260000, 7500, "mfj", "spouse", "Illinois", False, (0, 0, 0, 0)),
    ("MFJ $245k IL 2026 spouse covered (partial, bracket crossing)", 2026, 245000, 7500, "mfj", "spouse", "Illinois", False, (5250, 1183, 259.875, 1442.875)),
    ("Single $75k CA 2026 contrib $9,000 (excess)", 2026, 75000, 9000, "single", "me", "California", False, (7500, 1650, 697.50, 2347.50)),
    ("Single $120k CA 2026 neither covered", 2026, 120000, 7500, "single", "none", "California", False, (7500, 1650, 697.50, 2347.50)),
    ("MFS $50k covered 2026 ($0-$10k range)", 2026, 50000, 7500, "mfs", "me", "California", False, (0, 0, 0, 0)),
    ("MFS $5k spouse covered 2026 (partial)", 2026, 5000, 7500, "mfs", "spouse", "California", False, (3750, 0, 348.75, 348.75)),
    ("HoH $90k CA 2026 (phase-out 81-91k)", 2026, 90000, 7500, "hoh", "me", "California", False, (750, 90, 69.75, 159.75)),
    ("Single $15k CA 2026 (below std deduction)", 2026, 15000, 7500, "single", "me", "California", False, (7500, 0, 697.50, 697.50)),
    ("Single $75k CA 2025 age 50+ ($8,000)", 2025, 75000, 8000, "single", "me", "California", True, (8000, 1760, 744, 2504)),
    ("MFJ $160k TX 2026 covered (above 149k)", 2026, 160000, 7500, "mfj", "me", "Texas", False, (0, 0, 0, 0)),
]


def main():
    fails = 0
    for name, year, agi, contrib, filing, cover, state, age50, exp in CASES:
        r = calc(year, agi, contrib, filing, cover, state, age50)
        got = (r["deductible"], round(r["fed"], 2), round(r["state"], 2), round(r["total"], 2))
        ok = all(abs(g - e) < 0.51 for g, e in zip(got, exp))
        if not ok:
            fails += 1
        print(f"{'OK  ' if ok else 'FAIL'} {name:60s} got={got} exp={exp}")
    print("FAILS:", fails)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
