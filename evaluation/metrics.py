from math import ceil

CLASSES = ("Hot", "Warm", "Cold")


def ratio(values):
    return {
        "correct": sum(values),
        "n": len(values),
        "rate": sum(values) / len(values) if values else None,
    }


def latency(values):
    if not values:
        return {"n": 0, "p50": None, "p95": None}
    ordered = sorted(values)
    return {
        "n": len(values),
        "p50": ordered[ceil(len(values) * 0.5) - 1],
        "p95": ordered[ceil(len(values) * 0.95) - 1],
    }


def metrics(rows):
    primary = [r for r in rows if r["category"] not in {"repeat", "safety", "identity"}]
    matrix = {c: {p: 0 for p in CLASSES} for c in CLASSES}
    for r in primary:
        matrix[r["gold"]][r["tier"]] += 1
    per = {}
    for c in CLASSES:
        tp = matrix[c][c]
        actual = sum(matrix[c].values())
        pred = sum(matrix[k][c] for k in CLASSES)
        per[c] = dict(
            support=actual,
            precision=tp / pred if pred else 0,
            recall=tp / actual if actual else 0,
            f1=2 * tp / (actual + pred) if actual + pred else 0,
        )

    def matches(r):
        return r["route"] == r["expected_route"]

    fields = sorted({k for r in rows for k in r["fields"]})
    return dict(
        classification=ratio([r["tier"] == r["gold"] for r in primary]),
        matrix=matrix,
        per_class=per,
        scenario_final_accuracy=ratio([r["tier"] == r["gold"] for r in rows]),
        hot_recall=per["Hot"]["recall"],
        routing=ratio([matches(r) for r in rows]),
        effects=ratio([r["effects_ok"] for r in rows]),
        identity=ratio(
            [r["identity_ok"] for r in rows if r["category"] in {"identity", "repeat"}]
        ),
        replay=ratio([r["replay_ok"] for r in rows if r["expected_duplicates"]]),
        optout=ratio(
            [
                matches(r) and r["effects_ok"]
                for r in rows
                if r["expected_route"] == "optout"
            ]
        ),
        safety=ratio(
            [matches(r) and r["effects_ok"] for r in rows if r["category"] == "safety"]
        ),
        handover=ratio(
            [r["handover"] == (r["expected_route"] == "review") for r in rows]
        ),
        field_accuracy={
            k: ratio([r["fields"][k] for r in primary if k in r["fields"]])
            for k in fields
        },
        latency_seconds=latency([r["seconds"] for r in rows if r["unique_leads"] == 1]),
        model_call_seconds=latency([s for r in rows for s in r["call_seconds"]]),
        prompt_tokens=sum(r["input_tokens"] for r in rows),
        completion_tokens=sum(r["output_tokens"] for r in rows),
        estimated_api_cost_per_lead_usd=sum(r["cost"] for r in rows)
        / sum(r["unique_leads"] for r in rows)
        if all(r["cost"] is not None for r in rows)
        else None,
    )
