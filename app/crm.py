"""Transactional CRM operations. All functions receive an existing transaction."""

import hashlib
import json
import uuid
from app.domain import check_transition, score
from app.ingestion import identity_keys
from app.qualification import guard, unknown


class Conflict(ValueError):
    pass


def latest(tx, table, lead):
    if table not in {"scores", "qualifications"}:
        raise ValueError("Unexpected history table")
    return tx.one(f"SELECT * FROM {table} WHERE lead=? ORDER BY id DESC LIMIT 1", lead)


def transition(tx, lead, target, reason, correlation, now, actor="worker"):
    before = tx.one("SELECT status FROM leads WHERE id=?", lead)["status"]
    if before == target:
        return
    check_transition(before, target)
    tx.run("UPDATE leads SET status=?,updated=? WHERE id=?", target, now, lead)
    tx.run(
        "INSERT INTO activity(lead,previous,current,actor,reason,correlation,created) VALUES(?,?,?,?,?,?,?)",
        lead,
        before,
        target,
        actor,
        reason,
        correlation,
        now,
    )


def review(tx, lead, reason, correlation, now):
    item = latest(tx, "scores", lead)
    fields = latest(tx, "qualifications", lead)
    context = dict(
        score=json.loads(item["decision"]) if item else None,
        evidence=json.loads(fields["fields"])["evidence"] if fields else [],
        conversation_ids=[
            r["id"]
            for r in tx.all("SELECT id FROM messages WHERE lead=? ORDER BY id", lead)
        ],
        next_step="Inspect the conversation and evidence, verify consent and resolve the flagged issue.",
    )
    current = tx.one(
        "SELECT id FROM handovers WHERE lead=? AND status IN ('open','accepted')", lead
    )
    if current:
        tx.run(
            "UPDATE handovers SET reason=?,context=? WHERE id=?",
            reason,
            json.dumps(context),
            current["id"],
        )
    else:
        tx.run(
            "INSERT INTO handovers(lead,reason,context,owner,status,created) VALUES(?,?,?,'sales-desk','open',?)",
            lead,
            reason,
            json.dumps(context),
            now,
        )
    transition(tx, lead, "HANDED_OVER", reason, correlation, now)


def fallback(tx, lead, version, settings, reason, route, now):
    decision = score(unknown(), False, settings, provisional=reason)
    decision["recommended_action"] = route
    tx.run(
        "INSERT INTO scores(lead,version,decision,created) VALUES(?,?,?,?)",
        lead,
        version,
        json.dumps(decision),
        now,
    )


def ingest(tx, data, settings, now, fault):
    source, external = data["source"], data["event_id"]
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(encoded.encode()).hexdigest()
    prior = tx.one(
        "SELECT * FROM events WHERE source=? AND external=?", source, external
    )
    if prior:
        if prior["digest"] != digest:
            raise Conflict("Event ID already used with different content")
        return dict(
            lead_id=prior["lead"],
            event_id=prior["id"],
            duplicate=True,
            correlation_id=prior["correlation"],
        )
    keys = identity_keys(data)
    owners = {
        r["lead"]
        for key in keys
        if (r := tx.one("SELECT lead FROM identities WHERE kind=? AND value=?", *key))
    }
    clash = len(owners) > 1
    if len(owners) == 1:
        existing = next(iter(owners))
        clash = any(
            tx.one(
                "SELECT lead FROM identities WHERE lead=? AND kind=? AND value<>?",
                existing,
                kind,
                value,
            )
            for kind, value in keys
            if kind in {"email", "phone"}
        )
    if len(owners) == 1 and not clash:
        lead = next(iter(owners))
    else:
        lead = tx.run(
            "INSERT INTO leads(name,created,updated) VALUES(?,?,?)",
            data.get("name"),
            now,
            now,
        ).lastrowid
    if not clash:
        for kind, value in keys:
            tx.run(
                "INSERT OR IGNORE INTO identities(kind,value,lead) VALUES(?,?,?)",
                kind,
                value,
                lead,
            )
    correlation = uuid.uuid4().hex
    event = tx.run(
        "INSERT INTO events(lead,source,external,digest,payload,correlation,created) VALUES(?,?,?,?,?,?,?)",
        lead,
        source,
        external,
        digest,
        encoded,
        correlation,
        now,
    ).lastrowid
    tx.run(
        "INSERT INTO messages(lead,direction,body,correlation,created) VALUES(?,'in',?,?,?)",
        lead,
        data["message"],
        correlation,
        now,
    )
    tx.run(
        "UPDATE leads SET version=version+1, updated=?,name=coalesce(name,?) WHERE id=?",
        now,
        data.get("name"),
        lead,
    )
    rec = tx.one("SELECT * FROM leads WHERE id=?", lead)
    version = rec["version"]
    if version == 1:
        tx.run(
            "INSERT INTO activity(lead,current,actor,reason,correlation,created) VALUES(?,'NEW','webhook','captured',?,?)",
            lead,
            correlation,
            now,
        )
    flags = [
        guard(str(v))
        for k, v in data.items()
        if k not in {"event_id", "timestamp", "external_identity", "source"}
    ]
    action = (
        "optout"
        if "optout" in flags
        else "review"
        if clash or "review" in flags
        else None
    )
    if rec["status"] == "OPTED_OUT":
        action = "optout"
    if action or rec["status"] == "HANDED_OVER":
        reason = (
            "identity_conflict"
            if clash
            else "explicit_optout"
            if action == "optout"
            else "safety_review"
            if action
            else "active_review"
        )
        if reason == "active_review":
            pending = tx.one(
                "SELECT reason FROM handovers WHERE lead=? AND status IN ('open','accepted')",
                lead,
            )
            if pending:
                reason = pending["reason"]
        prior_score = latest(tx, "scores", lead)
        if not prior_score:
            fallback(tx, lead, version, settings, reason, action or "review", now)
        else:
            retained = json.loads(prior_score["decision"])
            retained.update(
                recommended_action=action or "review", policy_override=reason
            )
            retained.setdefault("carried_from_version", prior_score["version"])
            tx.run(
                "INSERT INTO scores(lead,version,decision,created) VALUES(?,?,?,?)",
                lead,
                version,
                json.dumps(retained),
                now,
            )
        if action == "optout":
            transition(tx, lead, "OPTED_OUT", reason, correlation, now, "webhook")
        else:
            review(tx, lead, reason, correlation, now)
    else:
        tx.run(
            "INSERT INTO jobs(lead,event,version,kind,due) VALUES(?,?,?,'qualify',?)",
            lead,
            event,
            version,
            now,
        )
    fault("ingest_commit")
    return dict(
        lead_id=lead, event_id=event, duplicate=False, correlation_id=correlation
    )
