"""How far our words agree with what the water companies say.

    python scripts/check_labels.py

There is no perfect truth for "groundwater or rain". Two things the companies have published are set beside our words:

1. The long-term reason they give for each overflow in the 2025 annual return. Only Southern, Wessex and Thames use the reason "groundwater inundation"
   widely, so only they are counted. "Surface water infiltration" is left out, because its definition takes in groundwater too.
2. The sewer systems for which Thames Water and Southern Water list a groundwater plan (data/company_plans.csv).

Nothing here was used to fit a level. Adds "company_view" to results/metrics.json.
"""

from __future__ import annotations

import json

import pandas as pd

from study import ROOT, tables

COMPANIES = ("Southern Water", "Thames Water", "Wessex Water")
WORDS = ("groundwater", "mixed", "not clear", "rain", "hardly spills", "no working record")


def counts(d):
    return {w: int((d.behaviour == w).sum()) for w in WORDS} | {"all": len(d)}


def main():
    o = tables.overflows().join(tables.answers()[["behaviour"]])
    says = o.company_reason_2025.fillna("")
    d = o[o.company.isin(COMPANIES) & (says != "")]
    gw = d.company_reason_2025.str.contains("GW inundation", case=False)
    other = ~gw & ~d.company_reason_2025.str.contains("infiltration", case=False)
    out = {"companies": COMPANIES}
    for name, q in (("groundwater", gw), ("another_reason", other)):
        out[f"company_says_{name}"] = counts(d[q])
        out[f"company_says_{name}_and_it_had_a_long_spill"] = counts(d[q & (d.long_spills > 0)])
    # how often we are right to say groundwater, if the company's word were the truth, against simply calling every long spill groundwater
    both = d[(gw | other) & (d.spill_days >= 10)]
    truth = both.company_reason_2025.str.contains("GW inundation", case=False)
    rules = {"ours": both.behaviour.isin(["groundwater", "mixed"])} | {f"longest_spill_{n}_days": both.longest_days >= n for n in (14, 30, 60)}
    out["rules"] = {k: {"called_groundwater": int(v.sum()), "company_agrees": round(float(truth[v].mean()), 3), "of_the_company_s_found": round(float(v[truth].mean()), 3)} for k, v in rules.items()}
    out["company_says_groundwater_among_all"] = round(float(truth.mean()), 3)
    p = pd.read_csv(ROOT / "data/company_plans.csv")
    best = {w: i for i, w in enumerate(WORDS)}
    p = p.join(o[["behaviour", "long_spills"]], on="id")
    p["rank"] = p.behaviour.map(best)
    systems = p.sort_values("rank").groupby(["company", "plan"], as_index=False).first()
    out["plans"] = {c: counts(g) | {"with_a_long_spill": int((g.long_spills > 0).sum())} for c, g in systems.groupby("company")}
    m = json.loads((ROOT / "results/metrics.json").read_text())
    m["company_view"] = out
    (ROOT / "results/metrics.json").write_text(json.dumps(m, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
