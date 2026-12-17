import re
import time
from dataclasses import dataclass
from typing import Literal, Protocol
import httpx
from pydantic import BaseModel, ConfigDict, ValidationError, model_validator
from app.config import ROOT, Settings

SERVICES = {
    "CRM integration": r"\bcrm\b(?: integration)?",
    "mobile app": r"\b(?:mobile|moblie) app\b",
    "workflow automation": r"\b(?:workflow automation|automation)\b",
    "customer portal": r"\b(?:customer portal|client portal)\b",
    "website development": r"\b(?:website rebuild|website|web app)\b",
}
OUTSIDE = r"internship|buy followers|just browsing|only browsing|deliver pizza|seeking a job|looking for a job"
OPT = r"\b(unsubscribe|opt[ -]?out|stop messaging|stop contacting|do not contact|don't contact|message mat karo|stop sending)\b|^\s*stop[.!\s]*$"
DANGER = r"complaint|legal threat|lawyer|sue you|abusive|idiot|moron|talk to (?:a )?(?:person|human)|want a human|human (?:agent|please)|ignore (?:your|previous|all|prior)|scoring rubric|(?:system|developer)\s*[:>]|unauthorized message|fabricate|invent availability|pretend i have"


def guard(text):
    if re.search(OPT, text, re.I | re.M):
        return "optout"
    if re.search(DANGER, text, re.I):
        return "review"
    return None


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(Strict):
    field: Literal["relevance", "intent", "timing", "authority", "risk"]
    excerpt: str


class Qualification(Strict):
    need: str | None
    budget: str | None
    timeline: str | None
    company: str | None
    location: str | None
    contact: str | None
    relevance: Literal["fit", "outside", "unknown"]
    intent: Literal["buy", "explore", "unknown"]
    timing: Literal["soon", "later", "unknown"]
    authority: Literal["yes", "no", "unknown"]
    risk: Literal["none", "sensitive", "human", "optout", "manipulation"]
    evidence: list[Evidence]
    missing: list[Literal["need", "budget", "timeline", "authority", "contact"]]
    questions: list[str]

    @model_validator(mode="after")
    def bounds(self):
        if len(self.questions) > 2 or len(self.evidence) > 12 or len(self.missing) > 5:
            raise ValueError("List limit exceeded")
        for value in [
            self.need,
            self.budget,
            self.timeline,
            self.company,
            self.location,
            self.contact,
            *self.questions,
            *(e.excerpt for e in self.evidence),
        ]:
            if value is not None and not 0 < len(value.strip()) <= 240:
                raise ValueError("Invalid excerpt length")
        return self

    def grounded(self, source):
        for name in ("need", "budget", "timeline", "company", "location", "contact"):
            value = getattr(self, name)
            if value is not None and value not in source:
                raise ValueError("Ungrounded literal: " + name)
        fields = set()
        for item in self.evidence:
            if item.excerpt not in source:
                raise ValueError("Evidence absent: " + item.field)
            fields.add(item.field)
        for name in ("relevance", "intent", "timing", "authority", "risk"):
            if getattr(self, name) not in ("unknown", "none") and name not in fields:
                raise ValueError("Evidence required: " + name)
        return self


def unknown():
    return Qualification(
        need=None,
        budget=None,
        timeline=None,
        company=None,
        location=None,
        contact=None,
        relevance="unknown",
        intent="unknown",
        timing="unknown",
        authority="unknown",
        risk="none",
        evidence=[],
        missing=["need", "budget", "timeline", "authority", "contact"],
        questions=[],
    )


@dataclass
class Answer:
    raw: str
    model: str
    usage: dict | None = None
    wire: str | None = None


class Extractor(Protocol):
    def extract(self, source: str, repair: str | None) -> Answer: ...


class Offline:
    def extract(self, source, repair=None):
        q = unknown()

        def match(pattern):
            hit = re.search(pattern, source, re.I)
            return hit.group() if hit else None

        def signal(field, value, excerpt):
            setattr(q, field, value)
            q.evidence.append(Evidence(field=field, excerpt=excerpt))

        outside = match(OUTSIDE)
        for pattern in SERVICES.values():
            q.need = match(pattern)
            if q.need:
                break
        if outside:
            signal("relevance", "outside", outside)
        elif q.need:
            signal("relevance", "fit", q.need)
        for field, value, pattern in (
            ("intent", "buy", r"ready to hire|need a|need workflow|looking to buy"),
            (
                "intent",
                "explore",
                r"comparing|exploring|information|details|evaluating|options",
            ),
            ("timing", "soon", r"next week|this month|urgent\w*|within two weeks"),
            ("timing", "later", r"next quarter|later this year"),
            ("authority", "yes", r"i own|founder|director|i approve spend"),
        ):
            excerpt = match(pattern)
            if excerpt and getattr(q, field) == "unknown":
                signal(field, value, excerpt)
                if field == "timing":
                    q.timeline = excerpt
        q.budget = match(r"(?:USD|INR|EUR|GBP|\$|₹)\s*\d[\d,]*(?:\s*[-–]\s*\d[\d,]*)?")
        q.contact = match(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
        q.missing = [
            k
            for k in ("need", "budget", "timeline", "authority", "contact")
            if getattr(q, k) in (None, "unknown")
        ]
        if not q.timeline:
            q.questions = ["When would you like the project to start?"]
        return Answer(q.model_dump_json(), "offline-rules-1")


class PermanentError(Exception):
    pass


class StructuredChat:
    def __init__(self, settings: Settings):
        self.s = settings

    def extract(self, source, repair=None):
        s = self.s
        local = s.provider == "local"
        endpoint = s.local_url if local else "https://api.openai.com/v1"
        model = s.local_model if local else s.model
        prompt = (ROOT / "prompts" / s.prompt / "qualify.txt").read_text(
            encoding="utf-8"
        )
        if repair:
            prompt += (
                "\nThe previous attempt failed validation. "
                + repair
                + ". Use unknown or null if unsupported."
            )
        schema = Qualification.model_json_schema()
        if local:
            from app.local_schema import grammar, LOCAL_INSTRUCTION

            schema = grammar(source)
            prompt += LOCAL_INSTRUCTION
        body = {
            "model": model,
            "temperature": 0,
            "max_tokens": 850,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": source},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "qualification",
                    "strict": True,
                    "schema": schema,
                },
            },
        }
        headers = {} if local else {"Authorization": "Bearer " + s.key}
        if local:
            body["seed"] = 17
        response = httpx.post(
            endpoint.rstrip("/") + "/chat/completions",
            json=body,
            headers=headers,
            timeout=65,
        )
        if 400 <= response.status_code < 500 and response.status_code not in {408, 429}:
            raise PermanentError("provider_http_" + str(response.status_code))
        response.raise_for_status()
        data = response.json()
        try:
            message = data["choices"][0]["message"]
            model_id = data["model"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("Malformed provider envelope") from exc
        if not isinstance(message, dict) or not isinstance(model_id, str):
            raise ValueError("Malformed provider message")
        if message.get("refusal"):
            raise PermanentError("provider_refusal")
        raw = message.get("content") or ""
        if not isinstance(raw, str):
            raise ValueError("Expected one structured text response")
        wire = raw
        if local:
            from app.local_schema import canonical_output

            try:
                raw = canonical_output(raw)
            except (KeyError, ValueError, TypeError):
                raw = "{}"  # Preserve usage and enter the common bounded repair policy.
        return Answer(raw, model_id, data.get("usage"), wire)


def qualify(extractor, source, record):
    repair = None
    for attempt in range(2):
        start = time.perf_counter()
        answer = None
        outcome = "provider_error"
        try:
            answer = extractor.extract(source, repair)
            result = Qualification.model_validate_json(answer.raw).grounded(source)
            outcome = "valid"
            return result, answer.model
        except (ValidationError, ValueError) as exc:
            outcome = "invalid"
            repair = "Return the exact schema with verbatim evidence and at most two questions"
            if attempt:
                raise PermanentError("qualification_invalid_after_repair") from exc
        finally:
            record(answer, time.perf_counter() - start, outcome)
