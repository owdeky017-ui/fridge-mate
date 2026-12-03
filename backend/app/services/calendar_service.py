"""RFC 5545 .ics calendar event generator for mobile/desktop expiry reminders."""

from datetime import date, datetime, timedelta, timezone
from ..schemas import ItemResponse


def _escape_ics(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def build_item_ics(item: ItemResponse) -> str:
    """Generate an .ics reminder scheduled at 18:00 local time the evening before expiry."""
    expiry = date.fromisoformat(item.expiry_date)
    today = date.today()
    reminder_day = expiry - timedelta(days=1)
    if reminder_day < today:
        reminder_day = today

    dt_start = f"{reminder_day.strftime('%Y%m%d')}T180000"
    dt_end = f"{reminder_day.strftime('%Y%m%d')}T183000"
    dt_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    summary = _escape_ics(f"Use soon: {item.name} (expires {item.expiry_date})")
    description_parts = [
        f"Item: {item.name}",
        f"State: {item.item_state} | Zone: {item.storage_zone} | Portion: {item.portion}",
        f"Store: {item.store}",
        f"Expiry date: {item.expiry_date}",
    ]
    if item.notes:
        description_parts.append(f"Notes: {item.notes}")
    description = _escape_ics("\n".join(description_parts))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//FridgeMate//Shelf-Life Reminder//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:fridgemate-item-{item.id}-{item.expiry_date}@local",
        f"DTSTAMP:{dt_stamp}",
        f"DTSTART:{dt_start}",
        f"DTEND:{dt_end}",
        f"SUMMARY:{summary}",
        f"DESCRIPTION:{description}",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{summary}",
        "TRIGGER:PT0M",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ]
    return "\r\n".join(lines)
