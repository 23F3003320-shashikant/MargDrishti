from collections import defaultdict
from backend.config import IRC_COUNTERMEASURES


def prescribe_and_optimize(hazards: list[dict], budget_inr: int) -> dict:
    enriched = []
    for h in hazards:
        spec = IRC_COUNTERMEASURES.get(h["type"], IRC_COUNTERMEASURES["custom_irad"])
        cost = spec["unit_cost_inr"]
        risk_reduction = round(h["risk_score"] * spec["cmf_reduction"], 2)
        enriched.append({
            **h,
            "irc_code": spec["irc_code"],
            "treatment": spec["treatment"],
            "cost_inr": cost,
            "cmf_reduction": spec["cmf_reduction"],
            "risk_reduction": risk_reduction,
            "efficiency_per_lakh": round((risk_reduction / cost) * 100000.0, 2),
            "selected": False,
        })

    # Exact 0/1 Knapsack DP (scaled to INR 1,000 units)
    n = len(enriched)
    cap = max(0, int(budget_inr // 1000))
    weights = [max(1, int(round(item["cost_inr"] / 1000.0))) for item in enriched]
    values = [item["risk_reduction"] for item in enriched]

    dp = [[0.0] * (cap + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w = weights[i - 1]
        v = values[i - 1]
        prev = dp[i - 1]
        curr = dp[i]
        for b in range(cap + 1):
            best = prev[b]
            if w <= b:
                cand = prev[b - w] + v
                if cand > best:
                    best = cand
            curr[b] = best

    selected_indices = set()
    rem = cap
    for i in range(n, 0, -1):
        if dp[i][rem] != dp[i - 1][rem]:
            selected_indices.add(i - 1)
            rem -= weights[i - 1]

    spent = 0
    selected_risk_red = 0.0
    total_reducible_risk = sum(item["risk_reduction"] for item in enriched)
    category_stats = defaultdict(lambda: {"funded": 0, "unfunded": 0, "cost_inr": 0})

    for idx, item in enumerate(enriched):
        cat = item["type"]
        if idx in selected_indices:
            item["selected"] = True
            spent += item["cost_inr"]
            selected_risk_red += item["risk_reduction"]
            category_stats[cat]["funded"] += 1
            category_stats[cat]["cost_inr"] += item["cost_inr"]
        else:
            category_stats[cat]["unfunded"] += 1

    enriched.sort(key=lambda x: (not x["selected"], -x["risk_reduction"]))

    risk_covered_pct = (
        round((selected_risk_red / total_reducible_risk) * 100.0, 1)
        if total_reducible_risk > 0
        else 0.0
    )

    return {
        "budget_inr": budget_inr,
        "spent_inr": spent,
        "remaining_inr": budget_inr - spent,
        "utilization_pct": round((spent / budget_inr) * 100.0, 1) if budget_inr > 0 else 0.0,
        "selected_count": len(selected_indices),
        "total_sites": len(enriched),
        "risk_covered_pct": risk_covered_pct,
        "selected_risk_reduction": round(selected_risk_red, 1),
        "total_reducible_risk": round(total_reducible_risk, 1),
        "category_breakdown": dict(category_stats),
        "sites": enriched,
    }