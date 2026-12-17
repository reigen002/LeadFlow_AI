import json
import hashlib
import random
import time
import uuid
import httpx
from sqlalchemy.exc import OperationalError
from app import calendar, crm
from app.config import Settings
from app.db import Database
from app.observability import emit
from app.domain import (
    ROUTE_STATE,
    route,
    score,
    service_name,
    enforce_outreach_constraints,
)
from app.qualification import (
    Offline,
    PermanentError,
    Qualification,
    StructuredChat,
    qualify,
)


class Workflow:
    def __init__(
        self,
        settings=None,
        *,
        clock=time.time,
        extractor=None,
        fault=lambda point: None,
    ):
        self.s = settings or Settings()
        self.db = Database(self.s.url)
        self.now = clock
        self.fault = fault
        self.extractor = extractor or (
            Offline() if self.s.provider == "mock" else StructuredChat(self.s)
        )

    def ingest(self, data):
        return self.db.write(
            lambda tx: crm.ingest(tx, data, self.s, self.now(), self.fault)
        )

    def claim(self, tx):
        now = self.now()
        job = tx.one(
            """SELECT * FROM jobs WHERE (status='ready' AND due<=?) OR
                     (status='running' AND expires<=?) ORDER BY due,id LIMIT 1""",
            now,
            now,
        )
        if job:
            job.update(lease=uuid.uuid4().hex, attempts=job["attempts"] + 1)
            tx.run(
                "UPDATE jobs SET status='running',attempts=?,lease=?,expires=? WHERE id=?",
                job["attempts"],
                job["lease"],
                now + 180,
                job["id"],
            )
        return job

    def current(self, tx, job):
        return tx.one(
            """SELECT l.* FROM jobs j JOIN leads l ON j.lead=l.id
                      WHERE j.id=? AND j.lease=? AND j.status='running' AND j.version=l.version
                      AND l.status NOT IN ('OPTED_OUT','HANDED_OVER')""",
            job["id"],
            job["lease"],
        )

    def finish(self, tx, job, state="done"):
        tx.run(
            "UPDATE jobs SET status=?,lease=NULL WHERE id=? AND lease=?",
            state,
            job["id"],
            job["lease"],
        )

    def prepare(self, tx, job):
        rec = self.current(tx, job)
        if not rec:
            self.finish(tx, job, "superseded")
            return
        event = tx.one("SELECT * FROM events WHERE id=?", job["event"])
        payload = json.loads(event["payload"])
        send = lambda kind, body: self.enqueue(
            tx, rec, kind, body, event["correlation"]
        )
        if calendar.booking_reply(
            tx, rec, payload["message"], event["correlation"], self.now(), self.s, send
        ):
            self.finish(tx, job)
            return
        previous = crm.latest(tx, "qualifications", rec["id"])
        rows = tx.all(
            "SELECT payload FROM events WHERE lead=? ORDER BY id DESC LIMIT 8",
            rec["id"],
        )
        parts = []
        for row in reversed(rows):
            data = json.loads(row["payload"])
            parts.append(
                "\n".join(
                    str(data[k])
                    for k in (
                        "name",
                        "company",
                        "location",
                        "email",
                        "phone",
                        "message",
                    )
                    if data.get(k)
                )
            )
        context = "\n---\n".join(parts)[-16000:]
        return rec, event, context, previous

    def enqueue(self, tx, rec, kind, body, correlation):
        lead, version = rec["id"], rec["version"]
        key = f"{lead}:{version}:{kind}"
        tx.run(
            """INSERT OR IGNORE INTO outbox(lead,version,kind,body,action_key,due,correlation)
               VALUES(?,?,?,?,?,?,?)""",
            lead,
            version,
            kind,
            body,
            key,
            self.now() + (self.s.followup if kind == "followup" else 0),
            correlation,
        )

    def commit(self, tx, job, event, q, model, repaired):
        rec = self.current(tx, job)
        if not rec:
            self.finish(tx, job, "superseded")
            return
        lead, version, corr, now = (
            rec["id"],
            rec["version"],
            event["correlation"],
            self.now(),
        )
        has_contact = bool(
            tx.one(
                "SELECT lead FROM identities WHERE lead=? AND kind IN ('email','phone','instagram')",
                lead,
            )
        )
        expired = job["kind"] == "timeout"
        clarified = bool(
            tx.one(
                "SELECT id FROM outbox WHERE lead=? AND kind='clarify' AND status='sent'",
                lead,
            )
        )
        d = score(
            q,
            has_contact,
            self.s,
            message=json.loads(event["payload"])["message"],
            repaired=repaired,
        )
        action = route(q, d, has_contact, expired, clarified)
        action = enforce_outreach_constraints(
            q, d, action, json.loads(event["payload"])["message"], self.s
        )
        if expired and d["tier"] == "Hot":
            d.update(
                tier="Warm",
                score=min(d["score"], self.s.hot - 1),
                reason="Clarification expired with unresolved evidence",
            )
            action = "review"
        d["recommended_action"] = action
        crm.transition(
            tx,
            lead,
            "QUALIFYING",
            "clarification_timeout" if expired else "qualification",
            corr,
            now,
        )
        tx.run(
            "INSERT INTO qualifications(lead,version,fields,provider,model,prompt,created) VALUES(?,?,?,?,?,?,?)",
            lead,
            version,
            q.model_dump_json(),
            self.s.provider,
            model,
            self.s.prompt,
            now,
        )
        tx.run(
            "INSERT INTO scores(lead,version,decision,created) VALUES(?,?,?,?)",
            lead,
            version,
            json.dumps(d),
            now,
        )
        crm.transition(tx, lead, "SCORED", d["rubric"], corr, now)
        send = lambda kind, body: self.enqueue(tx, rec, kind, body, corr)
        if action == "review":
            crm.review(
                tx,
                lead,
                "clarification_expired"
                if expired
                else q.risk
                if q.risk != "none"
                else "insufficient_evidence",
                corr,
                now,
            )
        elif action == "invite":
            if tx.one("SELECT lead FROM bookings WHERE lead=?", lead):
                crm.transition(
                    tx, lead, "MEETING_BOOKED", "existing_booking", corr, now
                )
            elif calendar.offer(tx, lead, now, self.s, send):
                crm.transition(
                    tx, lead, ROUTE_STATE[action], "slots_offered", corr, now
                )
            else:
                crm.review(tx, lead, "calendar_full", corr, now)
        elif action == "followup":
            if tx.one(
                "SELECT id FROM outbox WHERE lead=? AND kind='followup' AND status='sent'",
                lead,
            ):
                crm.transition(
                    tx, lead, "FOLLOW_UP_SENT", "previous_campaign_delivery", corr, now
                )
            else:
                topic = service_name(q.need)
                if topic == "technology project":
                    topic = service_name(json.loads(event["payload"])["message"])
                send(
                    "followup",
                    f"Thanks for your enquiry about {topic}. Would you like to discuss the project with our team?",
                )
        elif action == "clarify":
            send(
                "clarify",
                "When would you like to start?"
                if q.budget
                else "When would you like to start, and do you have a budget range in mind?",
            )
            crm.transition(
                tx, lead, ROUTE_STATE[action], "missing_commercial_details", corr, now
            )
        else:
            crm.transition(tx, lead, ROUTE_STATE[action], action, corr, now)
        self.fault("decision_commit")
        self.finish(tx, job)

    def job(self, job):
        snapshot = self.db.write(lambda tx: self.prepare(tx, job))
        if not snapshot:
            return
        rec, event, source, previous = snapshot
        repaired = False

        def record(answer, seconds, outcome):
            nonlocal repaired
            repaired |= outcome == "invalid"
            self.db.write(
                lambda tx: tx.run(
                    "INSERT INTO calls(lead,provider,model,prompt,seconds,usage,outcome,input_sha256,model_output) VALUES(?,?,?,?,?,?,?,?,?)",
                    rec["id"],
                    self.s.provider,
                    answer.model if answer else self.s.model,
                    self.s.prompt,
                    seconds,
                    json.dumps(answer.usage) if answer and answer.usage else None,
                    outcome,
                    hashlib.sha256(source.encode()).hexdigest(),
                    (answer.wire or answer.raw)[:12000] if answer else None,
                )
            )

        if job["kind"] == "timeout":
            q, model = (
                Qualification.model_validate_json(previous["fields"]),
                previous["model"],
            )
        else:
            q, model = qualify(self.extractor, source, record)
        self.db.write(lambda tx: self.commit(tx, job, event, q, model, repaired))

    def fail(self, tx, queue, item, exc):
        now = self.now()
        if queue == "jobs" and not self.current(tx, item):
            self.finish(tx, item, "superseded")
            return
        permanent = isinstance(exc, PermanentError)
        reason = str(exc) if permanent else type(exc).__name__
        if not permanent and item["attempts"] < 3:
            delay = 2 ** item["attempts"] * random.uniform(0.8, 1.2)
            tx.run(
                f"UPDATE {queue} SET status='ready',due=?,attempts=? WHERE id=?",
                now + delay,
                item["attempts"],
                item["id"],
            )
            return
        lead = item["lead"]
        tx.run(
            f"UPDATE {queue} SET status='dead',attempts=? WHERE id=?",
            item["attempts"],
            item["id"],
        )
        tx.run(
            "INSERT INTO errors(lead,queue,item,reason,created) VALUES(?,?,?,?,?)",
            lead,
            queue,
            item["id"],
            reason,
            now,
        )
        corr = (
            item.get("correlation")
            or tx.one("SELECT correlation FROM events WHERE id=?", item["event"])[
                "correlation"
            ]
        )
        if queue == "jobs":
            crm.fallback(tx, lead, item["version"], self.s, reason, "review", now)
        crm.review(tx, lead, reason, corr, now)

    def dispatch(self, tx):
        now = self.now()
        item = tx.one(
            "SELECT * FROM outbox WHERE status='ready' AND due<=? ORDER BY due,id LIMIT 1",
            now,
        )
        if not item:
            return False
        lead, kind = item["lead"], item["kind"]
        rec = tx.one("SELECT * FROM leads WHERE id=?", lead)
        count = tx.one("SELECT count(*) n FROM deliveries WHERE lead=?", lead)["n"]
        if (
            rec["version"] != item["version"]
            or rec["status"] in {"OPTED_OUT", "HANDED_OVER", "CLOSED"}
            or count >= self.s.cap
        ):
            tx.run("UPDATE outbox SET status='suppressed' WHERE id=?", item["id"])
            if (
                rec["version"] == item["version"]
                and count >= self.s.cap
                and rec["status"] not in {"OPTED_OUT", "HANDED_OVER", "CLOSED"}
            ):
                crm.review(tx, lead, "message_cap", item["correlation"], now)
            return True
        item["attempts"] += 1
        try:
            self.fault("delivery")
        except (TimeoutError, ConnectionError) as exc:
            self.fail(tx, "outbox", item, exc)
            return True
        receipt = tx.run(
            "INSERT OR IGNORE INTO deliveries VALUES(?,?,?)",
            item["action_key"],
            lead,
            now,
        )
        if receipt.rowcount:
            tx.run(
                "INSERT INTO messages(lead,direction,body,correlation,created) VALUES(?,'out',?,?,?)",
                lead,
                item["body"],
                item["correlation"],
                now,
            )
        self.fault("after_receipt")
        tx.run(
            "UPDATE outbox SET status='sent',attempts=? WHERE id=?",
            item["attempts"],
            item["id"],
        )
        if kind == "followup":
            crm.transition(
                tx,
                lead,
                "FOLLOW_UP_SENT",
                "simulated_delivery",
                item["correlation"],
                now,
            )
        if kind == "clarify":
            event = tx.one(
                "SELECT id FROM events WHERE correlation=?", item["correlation"]
            )
            tx.run(
                "INSERT OR IGNORE INTO jobs(lead,event,version,kind,due) VALUES(?,?,?,'timeout',?)",
                lead,
                event["id"],
                item["version"],
                now + self.s.clarify,
            )
        return True

    def tick(self):
        job = self.db.write(self.claim)
        if job:
            try:
                emit(
                    "job_claimed",
                    lead_id=job["lead"],
                    event_id=job["event"],
                    job_id=job["id"],
                    attempt=job["attempts"],
                )
                if job["attempts"] > 3:
                    raise PermanentError("lease_exhausted")
                self.job(job)
            except (
                httpx.HTTPError,
                TimeoutError,
                ConnectionError,
                OperationalError,
                PermanentError,
            ) as exc:
                emit(
                    "job_attempt_failed",
                    lead_id=job["lead"],
                    job_id=job["id"],
                    failure=type(exc).__name__,
                )
                self.db.write(
                    lambda tx, failure=exc: self.fail(tx, "jobs", job, failure)
                )
        delivery = self.db.write(self.dispatch)
        return bool(job or delivery)

    def drain(self):
        for _ in range(1000):
            if not self.tick():
                return
        raise RuntimeError("Worker drain limit exceeded")
