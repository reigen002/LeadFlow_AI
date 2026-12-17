import re
from typing import Annotated, Literal
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_validator,
)

Identifier = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Message = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)
]


class Common(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    event_id: Identifier
    name: Identifier | None = None
    email: str | None = None
    phone: str | None = None
    company: Identifier | None = None
    location: Identifier | None = None
    timestamp: AwareDatetime | None = None

    @field_validator("email", "phone", "name", "company", "location", mode="before")
    @classmethod
    def blank(cls, v):
        return None if isinstance(v, str) and not v.strip() else v

    @field_validator("email")
    @classmethod
    def address(cls, v):
        if v is not None and (
            len(v) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", v)
        ):
            raise ValueError("Expected a valid email address")
        return v.lower() if v else None

    @field_validator("phone")
    @classmethod
    def number(cls, v):
        if v is None:
            return None
        number = re.sub(r"[\s().-]", "", v)
        if number.startswith("00"):
            number = "+" + number[2:]
        if not re.fullmatch(r"\+[1-9]\d{7,14}", number):
            raise ValueError("Include international country code")
        return number


class Website(Common):
    message: Message
    visitor_id: Identifier | None = None


class Instagram(Common):
    kind: Literal["dm", "comment", "lead_form"]
    sender_id: Identifier
    text: Message
    handle: Identifier | None = None


def canonical(form: Website | Instagram):
    data = form.model_dump(mode="json", exclude_none=True)
    if isinstance(form, Instagram):
        data.update(
            source="instagram",
            external_identity=data.pop("sender_id"),
            message=data.pop("text"),
        )
    else:
        data.update(source="website", external_identity=data.pop("visitor_id", None))
    return data


def identity_keys(data):
    keys = [(k, data[k]) for k in ("email", "phone") if data.get(k)]
    if data.get("external_identity"):
        keys.append((data["source"], data["external_identity"]))
    return keys
