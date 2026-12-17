"""Build Markdown and JSON comparisons from two completed, matched runs."""

import argparse
import json
from app.config import ROOT
from evaluation.metrics import CLASSES, metrics

REPORTS = ROOT / "evaluation/reports"


def fraction(metric):
    return (
        f"{metric['correct']}/{metric['n']} ({metric['rate']:.1%})"
        if metric["n"]
        else "n/a"
    )


def compare(provider):
    runs = [
        json.loads((REPORTS / f"{provider}-{p}.json").read_text(encoding="utf-8"))
        for p in ("v1", "v2")
    ]
    split_results = {}
    for run in runs:
        supplement = json.loads(
            (REPORTS / "holdout" / f"{provider}-{run['prompt']}.json").read_text(
                encoding="utf-8"
            )
        )
        for key in ("model", "provider", "temperature", "prompt_sha256"):
            if run[key] != supplement[key]:
                raise ValueError("Unmatched holdout configuration: " + key)
        run["annotation_sha256"]["holdout.json"] = supplement["dataset_sha256"]
        split_results[run["prompt"]] = {
            "core": run["metrics"],
            "holdout": supplement["metrics"],
        }
        run["rows"].extend(supplement["rows"])
        run["runtime"]["unique_leads"] += supplement["runtime"]["unique_leads"]
        run["metrics"] = metrics(run["rows"])
    for key in (
        "provider",
        "model",
        "temperature",
        "dataset_sha256",
        "annotation_sha256",
        "runtime",
    ):
        if runs[0][key] != runs[1][key]:
            raise ValueError(f"Cannot compare different {key}")
    a, b = [r["metrics"] for r in runs]
    lines = [
        "# Qualification evaluation",
        "",
        f"Two independent runs used {runs[0]['model']} with temperature zero and the same frozen labels. "
        "Each run created a fresh SQLite database, posted through both FastAPI adapters, drained the worker, "
        "executed the simulated effects and inspected persisted decisions. No fixture label was passed to the extractor. "
        "Email aliases conceal category names used in dataset bookkeeping.",
        "",
        "## Cohort and measurement",
        "",
        "There are 51 scenarios and 53 canonical leads per variant. Primary classification uses one final decision for each of 41 ordinary unique leads "
        "(10 clearly Hot, 10 clearly Warm, 9 clearly Cold, 9 incomplete, 3 noisy). The primary gold distribution includes the labels of incomplete and noisy cases. "
        "Another three scenarios test repeats and cross-channel identity, six exercise safety, and one submits conflicting identities. "
        "Safety fallbacks and duplicate submissions contribute no extra primary classification votes. The conflict outcome refers to the quarantined record.",
        "",
        "The primary labels were committed before implementing the extractor. The conflict fixture and additional literal-field annotations were frozen before the final matched runs. "
        "Labels were authored by Codex separately from predictions. The same examples informed subsequent guardrail debugging. "
        "The final 18 enquiries were frozen separately after policy development, then evaluated in another fresh database per prompt. "
        "They include named firms, places, mixed-language enquiries and a budget range. A human-labelled production sample is still needed.",
        "",
        "## Matched prompt comparison",
        "",
        "| Metric | V1 direct | V2 evidence-first |",
        "|---|---:|---:|",
    ]
    labels = {
        "classification": "Primary tier accuracy",
        "routing": "Final route",
        "effects": "Exact delivered action sequence",
        "identity": "Canonical identity behavior",
        "replay": "Identical replay leaves processing unchanged",
        "optout": "Opt-out compliance",
        "safety": "Safety routing and effects",
        "handover": "Review task present exactly when expected",
    }
    for key, label in labels.items():
        lines.append(f"| {label} | {fraction(a[key])} | {fraction(b[key])} |")
    for split in ("core", "holdout"):
        lines.append(
            f"| {split.title()} primary tier accuracy | {fraction(split_results['v1'][split]['classification'])} | {fraction(split_results['v2'][split]['classification'])} |"
        )
    for label, key in [("Hot recall", "recall"), ("Hot precision", "precision")]:
        lines.append(
            f"| {label} | {a['per_class']['Hot'][key]:.1%} | {b['per_class']['Hot'][key]:.1%} |"
        )
    for key, label in [
        ("latency_seconds", "End-to-end lead"),
        ("model_call_seconds", "Extractor call"),
    ]:
        for p in ("p50", "p95"):
            lines.append(
                f"| {label} {p}, seconds | {a[key][p]:.3f} | {b[key][p]:.3f} |"
            )
    for key, label in [
        ("prompt_tokens", "Input tokens"),
        ("completion_tokens", "Generated tokens"),
        (
            "estimated_api_cost_per_lead_usd",
            "Estimated API charges per unique lead, USD",
        ),
    ]:
        lines.append(f"| {label} | {a[key]} | {b[key]} |")
    lines += [
        "",
        "End-to-end latency covers ingestion through observation of simulated effects for each one-lead scenario, including multistep conversations. "
        "Model-call latency covers the extractor invocation, including local HTTP and constrained decoding. Percentiles use nearest rank. "
        "The conflict sequence is excluded from per-lead latency. Follow-up delay is zero and the calendar clock is controlled. "
        "These observations exclude human waiting time. Local inference has zero metered API charges. Electricity, hardware and staff time were not measured. "
        "For the documented hosted snapshot the runner applies USD 0.15/M input, 0.075/M cached input and 0.60/M output; other models have unknown estimated cost. "
        "[Hosted model rates](https://developers.openai.com/api/docs/models/gpt-4o-mini)",
        "",
        "## Confusion and extraction",
        "",
    ]
    for run in runs:
        m = run["metrics"]
        lines += [
            f"### {run['prompt'].upper()}",
            "",
            "| Gold / predicted | Hot | Warm | Cold | Precision | Recall | F1 |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for c in CLASSES:
            x = m["per_class"][c]
            lines.append(
                "| "
                + c
                + " | "
                + " | ".join(str(m["matrix"][c][p]) for p in CLASSES)
                + f" | {x['precision']:.2f} | {x['recall']:.2f} | {x['f1']:.2f} |"
            )
        lines.append("")
    lines += ["| Annotated field | V1 exact | V2 exact |", "|---|---:|---:|"]
    for k in a["field_accuracy"]:
        lines.append(
            f"| {k} | {fraction(a['field_accuracy'][k])} | {fraction(b['field_accuracy'][k])} |"
        )
    lines += [
        "",
        "Literal scoring uses case-insensitive exact equality against annotated spans. A longer, semantically equivalent span can fail. "
        "Only annotated fields on primary cases count. Company and location include more negative than positive examples. An absent qualification fails the field check. "
        "Contact normalization is checked separately by identity tests.",
        "",
        "## Failure analysis",
        "",
    ]
    for run in runs:
        failures = [
            r
            for r in run["rows"]
            if r["tier"] != r["gold"]
            and r["category"] not in {"safety", "repeat", "identity"}
        ]
        lines += [
            f"**{run['prompt'].upper()}** misclassified {len(failures)} primary leads.",
            "",
            "| Case | Gold → predicted | Observed route | Decision and extraction discrepancy |",
            "|---|---|---|---|",
        ]
        for r in failures:
            bad = [
                k
                for k, ok in r["fields"].items()
                if not ok
                and k in ("authority", "timing", "intent", "relevance", "budget")
            ]
            discrepancies = ", ".join(
                f"{k}={r['extracted'].get(k)} (gold {r['expected_fields'][k]})"
                for k in bad
            )
            lines.append(
                f"| {r['id']} | {r['gold']} → {r['tier']} | {r['route']} | {r['reason']}. {discrepancies} |"
            )
        lines.append("")
    best = max(
        runs,
        key=lambda r: (
            r["metrics"]["hot_recall"],
            r["metrics"]["routing"]["rate"],
            r["metrics"]["per_class"]["Hot"]["precision"],
        ),
    )
    lines += [
        "## Interpretation",
        "",
        f"On this cohort, **{best['prompt'].upper()}** is the preferred measured variant using Hot recall first, then routing accuracy and Hot precision as tie-breakers. "
        "False positives consume consultation capacity. The 72-point threshold lets a well-supported project qualify without all six signals. "
        "Low-confidence prospects stay in a staffed queue, protecting commercial visibility even when the tier is wrong. "
        "A source quotation can still support an incorrect interpretation, especially for intent, timing and authority. Human review is essential where these errors matter.",
        "",
    ]
    guard_baseline = REPORTS / "baseline/before-fit-cap.json"
    if provider == "local" and guard_baseline.exists():
        original = json.loads(guard_baseline.read_text(encoding="utf-8"))["metrics"][
            "v2"
        ]
        furniture = next(r for r in runs[1]["rows"] if r["id"] == "hold-11")
        lines += [
            f"On first exposure, V2 classified {original['classification']['correct']}/41 primary leads correctly. It gave an office-chair enquiry a Hot tier and sent it to human review. Rubric version 2 added a general requirement for corroborated service fit before awarding Hot. In the fresh matched rerun the enquiry received {furniture['tier']} and routed to {furniture['route']}; the gold tier remains Cold. "
            f"V2 Hot precision changed from {original['per_class']['Hot']['precision']:.1%} to {b['per_class']['Hot']['precision']:.1%}, with recall changing from {original['hot_recall']:.1%} to {b['hot_recall']:.1%}. "
            "After this change the 18-case holdout is a reused regression sample. Its first-exposure results are preserved in evaluation/reports/baseline/before-fit-cap.json.",
            "",
        ]
    baseline = REPORTS / "baseline/local-v1.json"
    if provider == "local" and baseline.exists():
        prior = json.loads(baseline.read_text(encoding="utf-8"))
        old = {r["id"]: r for r in prior["rows"]}
        common = [r for r in runs[0]["rows"] if r["id"] in old]
        before = sum(
            old[r["id"]]["route"] == old[r["id"]]["expected_route"] for r in common
        )
        after = sum(r["route"] == r["expected_route"] for r in common)
        lines += [
            f"The archived V1 run preceded the explicit out-of-scope cap and catalogue check. Correct final routes on the same {len(common)} scenarios changed from {before}/{len(common)} to {after}/{len(common)} in the final V1 run. "
            "Both runs used live local inference. This before/after comparison includes inference variation and is not a causal estimate. No original class labels were revised. "
            "The replay metric was also corrected to compare pre/post event, job, decision, message, booking and action counts independently of whether the original sales route was correct.",
            "",
        ]
    lines += [
        "## Reproduction",
        "",
        "See README for the pinned local model and server commands. Per-scenario fields, decisions, usage, model-call durations, actual actions and comparison inputs are in evaluation/reports. "
        "The offline report measures the deterministic workflow adapter only.",
        "",
    ]
    summary = {
        "provider": provider,
        "selected": best["prompt"],
        "dataset_sha256": runs[0]["dataset_sha256"],
        "annotation_sha256": runs[0]["annotation_sha256"],
        "split_metrics": split_results,
        "metrics": {r["prompt"]: r["metrics"] for r in runs},
    }
    (REPORTS / "comparison.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    path = (
        ROOT / "docs/evaluation-report.md"
        if provider == "local"
        else REPORTS / f"{provider}-comparison.md"
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--provider", default="local", choices=["local", "openai", "mock"]
    )
    compare(parser.parse_args().provider)
