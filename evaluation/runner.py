"""Evaluate through FastAPI, SQLite, the worker and simulated delivery."""

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from fastapi.testclient import TestClient
from app.api import create_app
from app.config import ROOT, Settings
from app.workflow import Workflow
from evaluation.metrics import metrics

DATA = ROOT / "evaluation/datasets/heldout.json"
REPORTS = ROOT / "evaluation/reports"
STATES = {
    "BOOKING_IN_PROGRESS": "invite",
    "FOLLOW_UP_SENT": "followup",
    "OPTED_OUT": "optout",
    "HANDED_OVER": "review",
    "AWAITING_CLARIFICATION": "clarify",
    "PARKED": "park",
    "MEETING_BOOKED": "booked",
}


class Clock:
    def __init__(self):
        self.value = 1800000000.0

    def __call__(self):
        return self.value


def run(provider, prompt, cohort="core"):
    path = DATA if cohort == "core" else DATA.with_name("holdout.json")
    dataset = json.loads(path.read_text(encoding="utf-8"))
    annotations = {}
    if cohort == "core":
        dataset.extend(
            json.loads(DATA.with_name("identity.json").read_text(encoding="utf-8"))
        )
        annotations = json.loads(
            DATA.with_name("fields.json").read_text(encoding="utf-8")
        )
    rows = []
    with TemporaryDirectory() as directory:
        cfg = replace(
            Settings(provider=provider, prompt=prompt),
            url="sqlite:///" + Path(directory, "run.db").as_posix(),
            token="evaluation-only",
            followup=0,
        )
        clock = Clock()
        flow = Workflow(cfg, clock=clock)
        flow.db.migrate()
        with TestClient(
            create_app(flow), headers={"Authorization": "Bearer evaluation-only"}
        ) as client:
            for scenario in dataset:
                start = time.perf_counter()
                ids, duplicates = set(), 0
                seen = {}
                replay_checks = []
                for event in scenario["events"]:
                    payload = dict(event["payload"])
                    # Category names in fixture bookkeeping must never reach the extractor.
                    if payload.get("email"):
                        original = payload["email"]
                        alias = (
                            hashlib.sha256(original.lower().encode()).hexdigest()[:12]
                            + "@example.test"
                        )
                        payload["email"] = (
                            alias.upper() if original.isupper() else alias
                        )
                    event_key = (event["source"], payload["event_id"])

                    def footprint(lead_id):
                        rec = client.get(f"/api/leads/{lead_id}").json()
                        return tuple(
                            len(rec[k])
                            for k in (
                                "events",
                                "jobs",
                                "scores",
                                "messages",
                                "outbox",
                                "bookings",
                            )
                        )

                    prior = footprint(seen[event_key]) if event_key in seen else None
                    res = client.post("/webhooks/" + event["source"], json=payload)
                    res.raise_for_status()
                    ack = res.json()
                    lead = ack["lead_id"]
                    ids.add(lead)
                    duplicates += int(ack["duplicate"])
                    flow.drain()
                    if prior is not None:
                        replay_checks.append(
                            ack["duplicate"]
                            and seen[event_key] == lead
                            and prior == footprint(lead)
                        )
                    seen[event_key] = lead
                    # Run bounded provider retries while preserving the separate clarification observation window.
                    for _ in range(3):
                        with flow.db.read() as tx:
                            retry = tx.one(
                                "SELECT min(due) due FROM jobs WHERE lead=? AND kind='qualify' AND status='ready'",
                                lead,
                            )
                        if retry["due"] is None:
                            break
                        clock.value = max(clock.value, retry["due"])
                        flow.drain()
                rec = client.get(f"/api/leads/{lead}").json()
                seconds = time.perf_counter() - start
                gold = scenario["expected"]
                targets = {**gold["fields"], **annotations.get(scenario["id"], {})}
                q = rec["qualifications"][-1]["fields"] if rec["qualifications"] else {}
                effects = [
                    o["kind"]
                    for i in sorted(ids)
                    for o in client.get(f"/api/leads/{i}").json()["outbox"]
                    if o["status"] == "sent"
                ]
                with flow.db.read() as tx:
                    calls = [
                        call
                        for i in sorted(ids)
                        for call in tx.all("SELECT * FROM calls WHERE lead=?", i)
                    ]
                usage = [json.loads(c["usage"]) for c in calls if c["usage"]]
                inp = sum(u.get("prompt_tokens", 0) for u in usage)
                out = sum(u.get("completion_tokens", 0) for u in usage)
                cached = sum(
                    (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
                    for u in usage
                )
                cost = (
                    0
                    if provider in {"mock", "local"}
                    else ((inp - cached) * 0.15 + cached * 0.075 + out * 0.60) / 1e6
                    if cfg.model == "gpt-4o-mini-2024-07-18"
                    and len(usage) == len(calls)
                    else None
                )
                rows.append(
                    dict(
                        id=scenario["id"],
                        category=scenario["category"],
                        gold=gold["tier"],
                        tier=rec["scores"][-1]["decision"]["tier"],
                        route=STATES.get(rec["status"], rec["status"]),
                        expected_route=gold["route"],
                        effects=effects,
                        effects_ok=effects == gold["effects"],
                        identity_ok=len(ids) == gold["lead_count"],
                        expected_duplicates=gold["duplicate_count"],
                        replay_ok=duplicates == gold["duplicate_count"]
                        and all(replay_checks),
                        unique_leads=len(ids),
                        handover=bool(rec["handovers"]),
                        fields={
                            k: bool(q) and str(q.get(k)).casefold() == str(v).casefold()
                            for k, v in targets.items()
                        },
                        expected_fields=targets,
                        extracted=q,
                        decision=rec["scores"][-1]["decision"],
                        seconds=seconds,
                        call_seconds=[c["seconds"] for c in calls],
                        input_tokens=inp,
                        output_tokens=out,
                        cost=cost,
                        reason=rec["scores"][-1]["decision"]["reason"],
                        outcomes=[c["outcome"] for c in calls],
                    )
                )
                print(prompt, scenario["id"], rec["status"], flush=True)
        flow.db.engine.dispose()
    result = dict(
        provider=provider,
        prompt=prompt,
        model={"mock": "offline-rules-1", "local": cfg.local_label}.get(
            provider, cfg.model
        ),
        runtime={
            "temperature": 0,
            "local_seed": 17 if provider == "local" else None,
            "max_output_tokens": 850,
            "followup_delay_for_measurement": 0,
            "message_cap": cfg.cap,
            "thresholds": [cfg.warm, cfg.hot],
            "unique_leads": sum(r["unique_leads"] for r in rows),
        },
        annotation_sha256={
            name: hashlib.sha256(
                DATA.with_name(name).read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for name in ("fields.json", "identity.json")
        },
        temperature=0,
        dataset_sha256=hashlib.sha256(
            path.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest(),
        prompt_sha256=hashlib.sha256(
            (ROOT / "prompts" / prompt / "qualify.txt")
            .read_bytes()
            .replace(b"\r\n", b"\n")
        ).hexdigest(),
        metrics=metrics(rows),
        rows=rows,
    )
    folder = REPORTS if cohort == "core" else REPORTS / "holdout"
    folder.mkdir(exist_ok=True, parents=True)
    (folder / f"{provider}-{prompt}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--provider", choices=["mock", "local", "openai"], default="mock")
    p.add_argument("--prompt", choices=["v1", "v2"], default="v2")
    p.add_argument("--cohort", choices=["core", "holdout", "all"], default="all")
    a = p.parse_args()
    for cohort in ("core", "holdout") if a.cohort == "all" else (a.cohort,):
        run(a.provider, a.prompt, cohort)
