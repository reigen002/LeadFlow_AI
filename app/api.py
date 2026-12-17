import hmac
import json
from typing import Literal
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError
from app import crm
from app.config import ROOT
from app.budget import budget_view
from app.ingestion import Instagram, Website, canonical
from app.observability import emit
from app.workflow import Workflow


class Receipt(BaseModel):
    lead_id: int
    event_id: int
    duplicate: bool
    correlation_id: str


def create_app(flow=None):
    flow = flow or Workflow()
    api = FastAPI(title="LeadFlow", version="1.0")

    @api.middleware("http")
    async def size_limit(request: Request, call_next):
        if request.method == "POST":
            size = 0
            chunks = []
            async for chunk in request.stream():
                size += len(chunk)
                if size > 32768:
                    return JSONResponse({"detail": "Request exceeds 32 KiB"}, 413)
                chunks.append(chunk)
            request._body = b"".join(chunks)
        return await call_next(request)

    @api.exception_handler(crm.Conflict)
    async def conflict(_, exc):
        return JSONResponse({"detail": str(exc)}, 409)

    @api.exception_handler(OperationalError)
    async def unavailable(_, exc):
        return JSONResponse(
            {"detail": "CRM temporarily unavailable. Retry with the same event ID."},
            503,
        )

    def authorized(authorization: str = Header(default="")):
        if not flow.s.token or not hmac.compare_digest(
            authorization.encode(), ("Bearer " + flow.s.token).encode()
        ):
            raise HTTPException(401, "Operator token required")

    protect = [Depends(authorized)]

    def accept(form):
        receipt = flow.ingest(canonical(form))
        emit("webhook_accepted", **receipt)
        return receipt

    @api.post("/webhooks/website", status_code=202, response_model=Receipt)
    def website(form: Website):
        return accept(form)

    @api.post("/webhooks/instagram", status_code=202, response_model=Receipt)
    def instagram(form: Instagram):
        return accept(form)

    @api.get("/health")
    def health():
        with flow.db.read() as tx:
            tx.one("SELECT id FROM leads LIMIT 1")
        return {"status": "ok", "delivery": "simulation", "provider": flow.s.provider}

    @api.get("/api/leads", dependencies=protect)
    def leads():
        with flow.db.read() as tx:
            rows = tx.all("""SELECT l.*, (SELECT decision FROM scores WHERE lead=l.id ORDER BY id DESC LIMIT 1) decision,
                          (SELECT group_concat(DISTINCT source) FROM events WHERE lead=l.id) sources FROM leads l ORDER BY updated DESC,id DESC""")
        return [
            dict(r, decision=json.loads(r["decision"]) if r["decision"] else None)
            for r in rows
        ]

    @api.get("/api/leads/{lead}", dependencies=protect)
    def detail(lead: int):
        with flow.db.read() as tx:
            rec = tx.one("SELECT * FROM leads WHERE id=?", lead)
            if not rec:
                raise HTTPException(404, "Unknown lead")
            for table in (
                "identities",
                "events",
                "qualifications",
                "scores",
                "messages",
                "activity",
                "handovers",
                "jobs",
                "outbox",
                "bookings",
            ):
                rows = tx.all(
                    f"SELECT * FROM {table} WHERE lead=? ORDER BY rowid", lead
                )
                for row in rows:
                    for key in ("fields", "decision", "context", "payload"):
                        if key in row:
                            row[key] = json.loads(row[key])
                    if table == "qualifications":
                        row["budget"] = budget_view(row["fields"]["budget"]).model_dump(
                            mode="json"
                        )
                    row.pop("lease", None)
                rec[table] = rows
            return rec

    @api.get("/api/queues", dependencies=protect)
    def queues():
        with flow.db.read() as tx:
            return {
                k: tx.all(f"SELECT * FROM {k} ORDER BY id DESC")
                for k in ("handovers", "errors")
            }

    @api.post("/api/handovers/{item}/{action}", dependencies=protect)
    def handover(item: int, action: Literal["accept", "resolve"]):
        def work(tx):
            row = tx.one("SELECT * FROM handovers WHERE id=?", item)
            if not row:
                raise HTTPException(404, "Unknown handover")
            required, target = (
                ("open", "accepted") if action == "accept" else ("accepted", "resolved")
            )
            if row["status"] != required:
                raise crm.Conflict("Handover is not in the required state")
            tx.run("UPDATE handovers SET status=? WHERE id=?", target, item)
            lead = row["lead"]
            if (
                target == "resolved"
                and tx.one("SELECT status FROM leads WHERE id=?", lead)["status"]
                == "HANDED_OVER"
            ):
                crm.transition(
                    tx,
                    lead,
                    "CLOSED",
                    "operator_resolved",
                    f"handover-{item}",
                    flow.now(),
                    "operator",
                )
            return {"status": target}

        return flow.db.write(work)

    @api.post("/api/errors/{item}/replay", dependencies=protect)
    def replay(item: int):
        def work(tx):
            err = tx.one("SELECT * FROM errors WHERE id=?", item)
            if not err:
                raise HTTPException(404, "Unknown error")
            table, lead = err["queue"], err["lead"]
            if table not in {"jobs", "outbox"}:
                raise crm.Conflict("Unsupported queue")
            rec = tx.one("SELECT * FROM leads WHERE id=?", lead)
            task = tx.one(f"SELECT * FROM {table} WHERE id=?", err["item"])
            if (
                err["status"] != "open"
                or rec["version"] != task["version"]
                or rec["status"] != "HANDED_OVER"
            ):
                raise crm.Conflict(
                    "Replay requires current version and active failure handover"
                )
            tx.run("UPDATE errors SET status='replayed' WHERE id=?", item)
            tx.run(
                "UPDATE handovers SET status='resolved' WHERE lead=? AND status IN ('accepted','open')",
                lead,
            )
            corr = f"replay-{item}"
            crm.transition(
                tx, lead, "CLOSED", "operator_replay", corr, flow.now(), "operator"
            )
            crm.transition(
                tx, lead, "QUALIFYING", "operator_replay", corr, flow.now(), "operator"
            )
            if table == "outbox":
                crm.transition(
                    tx, lead, "SCORED", "restore_decision", corr, flow.now(), "operator"
                )
                state = {
                    "invite": "BOOKING_IN_PROGRESS",
                    "selection": "BOOKING_IN_PROGRESS",
                    "confirmation": "MEETING_BOOKED",
                    "clarify": "AWAITING_CLARIFICATION",
                }.get(task["kind"])
                if state:
                    crm.transition(
                        tx, lead, state, "restore_action", corr, flow.now(), "operator"
                    )
            tx.run(
                f"UPDATE {table} SET status='ready',attempts=0,due=? WHERE id=?",
                flow.now(),
                task["id"],
            )
            return {"status": "ready"}

        return flow.db.write(work)

    @api.get("/api/evaluation", dependencies=protect)
    def evaluation():
        folder = ROOT / "evaluation/reports"
        runs = []
        for cohort, directory in (("Core", folder), ("Holdout", folder / "holdout")):
            for file in sorted(directory.glob("*.json")):
                if file.name == "comparison.json":
                    continue
                report = json.loads(file.read_text(encoding="utf-8"))
                runs.append(
                    {
                        key: report[key]
                        for key in ("provider", "prompt", "model", "metrics")
                    }
                    | {"cohort": cohort}
                )
        comparison = folder / "comparison.json"
        if comparison.is_file():
            report = json.loads(comparison.read_text(encoding="utf-8"))
            for prompt, measured in report["metrics"].items():
                model = next(
                    (
                        r["model"]
                        for r in runs
                        if r["provider"] == report["provider"] and r["prompt"] == prompt
                    ),
                    report["provider"],
                )
                runs.insert(
                    0,
                    dict(
                        provider=report["provider"],
                        model=model,
                        prompt=prompt,
                        metrics=measured,
                        cohort="Combined",
                    ),
                )
        return runs

    if (ROOT / "frontend/dist").is_dir():
        api.mount(
            "/",
            StaticFiles(directory=ROOT / "frontend/dist", html=True),
            name="console",
        )
    return api


app = create_app()
