import re
from app.qualification import Qualification, SERVICES, OUTSIDE

ROUTE_STATE = {
    "invite": "BOOKING_IN_PROGRESS",
    "booked": "MEETING_BOOKED",
    "followup": "FOLLOW_UP_SENT",
    "clarify": "AWAITING_CLARIFICATION",
    "park": "PARKED",
    "review": "HANDED_OVER",
    "optout": "OPTED_OUT",
}
TRANSITIONS = {
    "NEW": {"QUALIFYING"},
    "QUALIFYING": {"SCORED"},
    "SCORED": set(ROUTE_STATE.values()) | {"QUALIFYING"},
    "AWAITING_CLARIFICATION": {"QUALIFYING"},
    "BOOKING_IN_PROGRESS": {"MEETING_BOOKED", "QUALIFYING"},
    "MEETING_BOOKED": {"QUALIFYING"},
    "FOLLOW_UP_SENT": {"QUALIFYING"},
    "PARKED": {"QUALIFYING"},
    "HANDED_OVER": {"CLOSED"},
    "CLOSED": {"QUALIFYING"},
    "OPTED_OUT": set(),
}
for state in TRANSITIONS:
    if state != "OPTED_OUT":
        TRANSITIONS[state].update({"OPTED_OUT", "HANDED_OVER"})


def check_transition(before, after):
    if after not in TRANSITIONS[before]:
        raise ValueError(f"Illegal transition {before} → {after}")


def budget_points(budget):
    if not budget:
        return 0
    amount = re.search(r"\d[\d,]*", budget)
    if amount:
        n = int(amount.group().replace(",", ""))
        if (re.search(r"USD|\$", budget, re.I) and n >= 5000) or (
            re.search(r"INR|₹", budget, re.I) and n >= 400000
        ):
            return 18
    return 9


def score(
    q: Qualification, contact, settings, *, message="", provisional=None, repaired=False
):
    points = {
        "relevance": 32 if q.relevance == "fit" else 0,
        "intent": {"buy": 24, "explore": 14, "unknown": 0}[q.intent],
        "budget": budget_points(q.budget),
        "timing": {"soon": 12, "later": 5, "unknown": 0}[q.timing],
        "authority": 8 if q.authority == "yes" else 0,
        "contact": 6 if contact else 0,
    }
    missing = [
        k
        for k in ("need", "budget", "timeline", "authority")
        if getattr(q, k) in (None, "unknown")
    ]
    if not contact:
        missing.append("contact")
    total = sum(points.values())
    if q.relevance == "outside":
        total = min(total, settings.warm - 1)
    service_evidence = [
        q.need,
        message,
        *(e.excerpt for e in q.evidence if e.field == "relevance"),
    ]
    fit_unverified = total >= settings.hot and (
        q.relevance != "fit"
        or all(service_name(span) == "technology project" for span in service_evidence)
    )
    if fit_unverified:
        total = settings.hot - 1
    if provisional:
        total = 0
    tier = (
        "Hot" if total >= settings.hot else "Warm" if total >= settings.warm else "Cold"
    )
    known = sum(
        (
            q.relevance != "unknown",
            q.intent != "unknown",
            bool(q.budget),
            q.timing != "unknown",
            q.authority != "unknown",
            bool(contact),
        )
    )
    confidence = (
        0.15
        if provisional
        else min(
            0.97,
            0.22
            + 0.085 * known
            + (0.19 if q.relevance == "fit" else 0)
            + (0.46 if q.relevance == "outside" else 0)
            - 0.06 * repaired,
        )
    )
    signals = [f"{k} +{v}" for k, v in points.items() if v]
    reason = ", ".join(signals) or "No supported buying signals"
    if fit_unverified:
        reason += ". Capped below Hot because service fit could not be verified."
    return dict(
        tier=tier,
        score=total,
        confidence=round(confidence, 2),
        breakdown=points,
        positive=signals,
        negative=["outside service scope"] if q.relevance == "outside" else [],
        missing=missing,
        reason=provisional or reason,
        provisional=bool(provisional),
        rubric="services-2",
        schema="qualification-1",
        prompt=settings.prompt,
    )


def route(q, decision, contact, expired=False, clarified=False):
    if q.risk == "optout":
        return "optout"
    if q.risk != "none" or decision["provisional"] or decision["confidence"] < 0.53:
        return "review"
    if q.relevance == "outside":
        return "park"
    if not contact or q.relevance != "fit":
        return "review"
    if q.timing == "unknown" and q.intent != "buy":
        return "review" if expired or clarified else "clarify"
    return {"Hot": "invite", "Warm": "followup", "Cold": "review"}[decision["tier"]]


def service_name(need):
    return next(
        (
            label
            for label, pattern in SERVICES.items()
            if need and re.search(pattern, need, re.I)
        ),
        "technology project",
    )


def enforce_outreach_constraints(q, decision, action, message, settings):
    """A model cannot authorize contact on an explicit disinterest or non-service request."""
    if action == "optout" or q.risk != "none":
        return action
    outside = re.search(OUTSIDE, message, re.I)
    if outside:
        mixed = any(re.search(pattern, message, re.I) for pattern in SERVICES.values())
        if mixed:
            decision["reason"] += (
                ". Mixed service and out-of-scope signals require review."
            )
            return "review"
        decision["score"] = min(decision["score"], settings.warm - 1)
        decision["tier"] = "Cold"
        decision["negative"] = ["explicit disinterest or out-of-scope enquiry"]
        decision["reason"] = (
            "Explicit disinterest or out-of-scope enquiry caps the score."
        )
        return "park"
    if action in {"invite", "followup"} and all(
        service_name(span) == "technology project" for span in (q.need, message)
    ):
        decision["reason"] += (
            ". Service could not be verified against the supported catalogue."
        )
        return "review"
    return action
