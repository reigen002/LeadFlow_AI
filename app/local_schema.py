"""Grammar for a small local decoder. Literal candidates are derived only from the input."""

import re
from app.qualification import Qualification

LABELS = {
    "relevance": ["fit", "outside"],
    "intent": ["buy", "explore"],
    "timing": ["soon", "later"],
    "authority": ["yes", "no"],
    "risk": ["sensitive", "human", "optout", "manipulation"],
}


def obj(props):
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


def nullable(schema):
    return {"anyOf": [{"type": "null"}, schema]} if schema else {"type": "null"}


def options(values):
    values = sorted(set(values))
    return {"type": "string", "enum": values} if values else None


def grammar(source):
    # For short conversations, constrain literal generation to observed word spans.
    # Longer conversations rely on post-generation substring validation to bound grammar size.
    words = list(re.finditer(r"[^\s,;.!?]+", source))
    phrases = {"type": "string"}
    if len(words) <= 100:
        phrases = options(
            source[w.start() : end.end()]
            for i, w in enumerate(words)
            for end in words[i : i + 7]
            if "\n" not in source[w.start() : end.end()]
            and end.end() - w.start() <= 180
        )
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n", source)
        if s.strip() and len(s.strip()) <= 240
    ]
    quote = options(sentences) or {"type": "string"}
    budgets = re.findall(
        r"(?:(?:USD|INR|EUR|GBP|\$|₹)\s*\d[\d,.]*(?:\s*[-–]\s*\d[\d,.]*)?(?:\s*[kK]\b)?|\d[\d,.]*\s*(?:lakh|lakhs|crore|dollars|rupees|USD|INR))",
        source,
        re.I,
    )
    contacts = re.findall(r"[\w.+-]+@[\w.-]+\.\w+|\+\d[\d -]{6,}\d", source)
    props = {k: nullable(phrases) for k in ("need", "timeline", "company", "location")}
    props.update(
        budget=nullable(options(b.rstrip(".,") for b in budgets)),
        contact=nullable(options(contacts)),
    )
    categories = {}
    for name, values in LABELS.items():
        default = "none" if name == "risk" else "unknown"
        categories[name] = obj({"value": options([*values, default]), "excerpt": quote})
    return obj({**categories, **props})


LOCAL_INSTRUCTION = """
The local wire format pairs each known categorical value with its supporting sentence.
Use null for absent or uncertain values. The decoder supplies the allowed values.
need, timeline, company, location, budget and contact are literal spans or null.
Always output relevance, intent, timing, authority and risk first. Each has {"value":label,"excerpt":source sentence}.
Use relevance fit/outside/unknown, intent buy/explore/unknown, timing soon/later/unknown, authority yes/no/unknown, risk none/sensitive/human/optout/manipulation. For unknown or none select a sentence as context. It is discarded during import.
A technology services request is fit. Student/job/spam enquiries are outside. Intent buy means requested delivery or hire, explore means researching options. Soon means urgent or within one month. Mark authority yes only for someone authorized to buy. Risk is none for ordinary enquiries. Company names and locations require explicit named entities.
Only fill what the user actually said. Missing fields and clarification questions are computed from these observations.
"""


def canonical_output(raw):
    import json

    data = json.loads(raw)
    evidence = []
    for k in LABELS:
        claim = data[k]
        data[k] = claim["value"] if claim else "none" if k == "risk" else "unknown"
        if claim and data[k] not in ("none", "unknown"):
            evidence.append({"field": k, "excerpt": claim["excerpt"]})
    data["evidence"] = evidence
    data["missing"] = [
        k
        for k in ("need", "budget", "timeline", "authority", "contact")
        if data[k] in (None, "unknown")
    ]
    data["questions"] = (
        ["When would you like to start?"] if not data["timeline"] else []
    )
    return Qualification.model_validate(data).model_dump_json()
