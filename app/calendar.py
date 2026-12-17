from datetime import datetime, timezone, timedelta
import json
import re
from app.crm import transition, review


def available(tx, now, days):
    today = datetime.fromtimestamp(now, timezone.utc).date()
    taken = {r["slot"] for r in tx.all("SELECT slot FROM bookings")}
    candidates = [
        f"{today + timedelta(days=n)} {hour}:00 UTC"
        for n in range(1, days + 1)
        for hour in ("10", "14")
    ]
    return [slot for slot in candidates if slot not in taken][:3]


def offer(tx, lead, now, settings, enqueue):
    slots = available(tx, now, settings.days)
    if not slots:
        return False
    tx.run(
        "UPDATE leads SET offered=?,selected=NULL WHERE id=?", json.dumps(slots), lead
    )
    menu = ", ".join(f"{i}. {slot}" for i, slot in enumerate(slots, 1))
    enqueue(
        "invite",
        f"Choose a simulated Google Meet consultation. {menu}. Reply SELECT and the number.",
    )
    return True


def booking_reply(tx, rec, text, correlation, now, settings, enqueue):
    lead = rec["id"]
    choice = re.fullmatch(r"select\s+([1-9][0-9]?)", text.strip(), re.I)
    confirm = text.strip().casefold() == "confirm"
    booked = tx.one("SELECT slot FROM bookings WHERE lead=?", lead)
    if booked and (choice or confirm):
        if not tx.one(
            "SELECT id FROM outbox WHERE lead=? AND kind='confirmation' AND status='sent'",
            lead,
        ):
            enqueue(
                "confirmation",
                f"Simulated Google Meet consultation booked for {booked['slot']}.",
            )
        return True
    if rec["status"] != "BOOKING_IN_PROGRESS" or not (choice or confirm):
        return False
    slots = json.loads(rec["offered"])
    slot = (
        rec["selected"]
        if confirm
        else slots[int(choice[1]) - 1]
        if int(choice[1]) <= len(slots)
        else None
    )
    if slot and (
        slot <= datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        or tx.one("SELECT lead FROM bookings WHERE slot=?", slot)
    ):
        slot = None
    if not slot:
        if not offer(tx, lead, now, settings, enqueue):
            review(tx, lead, "calendar_full", correlation, now)
    elif confirm:
        if (
            tx.one("SELECT count(*) n FROM deliveries WHERE lead=?", lead)["n"]
            >= settings.cap
        ):
            review(tx, lead, "message_cap", correlation, now)
            return True
        tx.run(
            "INSERT INTO bookings(lead,slot,platform,created) VALUES(?,?,'Google Meet (simulated)',?)",
            lead,
            slot,
            now,
        )
        transition(tx, lead, "MEETING_BOOKED", "slot_confirmed", correlation, now)
        enqueue(
            "confirmation", f"Simulated Google Meet consultation booked for {slot}."
        )
    else:
        tx.run("UPDATE leads SET selected=? WHERE id=?", slot, lead)
        enqueue(
            "selection",
            f"You selected {slot}. Reply CONFIRM to book this simulated slot.",
        )
    return True
