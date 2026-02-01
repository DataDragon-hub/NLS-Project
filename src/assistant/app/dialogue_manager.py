from __future__ import annotations

from datetime import datetime, timedelta, date
from typing import Any, Dict, List, Optional, Tuple
import re

from ..services.nlu_service import parse
from ..services.weather_service import get_weather
from ..services.calendar_service import (
    create_event,
    list_events,
    update_event,
    delete_event,
)
from ..utils.log_utils import setup_logger
from .dialogue_state import DialogueState

logger = setup_logger()


def _pick_forecast_day(
    weather_json: Dict[str, Any],
    requested_day: Optional[str],
) -> Optional[Dict[str, Any]]:
    forecast = weather_json.get("forecast", [])
    if not forecast:
        return None

    if not requested_day or requested_day.lower() == "today":
        return forecast[0]

    if requested_day.lower() == "tomorrow":
        return forecast[1] if len(forecast) > 1 else forecast[0]

    req = requested_day.lower()
    for item in forecast:
        if item.get("day", "").lower() == req:
            return item

    return None


def _format_single_day(place: str, item: Dict[str, Any]) -> str:
    day = item.get("day", "that day")
    cond = item.get("weather", "unknown")
    temp = item.get("temperature", {})
    tmin, tmax = temp.get("min", "?"), temp.get("max", "?")
    return (
        f"In {place} on {day}, it will be {cond}, "
        f"with temperatures between {tmin} and {tmax} degrees."
    )


def _as_event_list(obj: Any) -> List[Dict[str, Any]]:
    if isinstance(obj, list):
        return [e for e in obj if isinstance(e, dict)]

    if isinstance(obj, dict):
        for key in ("events", "data", "items", "result"):
            v = obj.get(key)
            if isinstance(v, list):
                return [e for e in v if isinstance(e, dict)]
        if "id" in obj:
            return [obj]

    return []


def _parse_iso_dt(s: Any) -> Optional[datetime]:
    if not isinstance(s, str) or not s:
        return None
    try:
        return datetime.fromisoformat(s)
    except Exception:
        return None


def _event_start_dt(e: Dict[str, Any]) -> Optional[datetime]:
    return _parse_iso_dt(e.get("start_time"))


def _next_event(events: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    now = datetime.now()
    upcoming = []

    for e in events:
        st = _event_start_dt(e)
        if st and st >= now:
            upcoming.append((st, e))

    if not upcoming:
        return None

    upcoming.sort(key=lambda x: x[0])
    return upcoming[0][1]


def _event_on_date(events: List[Dict[str, Any]], d: date) -> Optional[Dict[str, Any]]:
    candidates = []
    for e in events:
        st = _event_start_dt(e)
        if st and st.date() == d:
            candidates.append((st, e))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0])
    return candidates[0][1]


def _extract_new_location(raw_text: str) -> Optional[str]:
    m = re.search(r"\bto\s+(.+)$", raw_text.lower())
    if m:
        return m.group(1).strip(" .").title()
    return None


def _extract_time(text: str) -> Optional[tuple[int, int]]:
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", (text or "").lower())
    if not m:
        return None

    h = int(m.group(1))
    mi = int(m.group(2) or 0)
    ap = m.group(3)

    if ap == "pm" and h != 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0

    if 0 <= h <= 23 and 0 <= mi <= 59:
        return (h, mi)
    return None


def _resolve_start_datetime_from_text(day_slot: Optional[str], date_text: str) -> Optional[datetime]:
    now = datetime.now()
    low = (date_text or "").lower()

    tm = _extract_time(low)
    hour, minute = tm if tm else (9, 0)

    if "tomorrow" in low or day_slot == "tomorrow":
        d = now.date() + timedelta(days=1)
        return datetime(d.year, d.month, d.day, hour, minute)

    if "today" in low or day_slot == "today":
        d = now.date()
        return datetime(d.year, d.month, d.day, hour, minute)

    months = {
        "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
        "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    }

    mnum = None
    for name, num in months.items():
        if name in low:
            mnum = num
            break

    dmatch = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", low)
    if mnum and dmatch:
        return datetime(now.year, mnum, int(dmatch.group(1)), hour, minute)

    return None


def handle(text: str, state: DialogueState) -> Tuple[str, DialogueState]:
    nlu = parse(text)
    state.last_intent = nlu.intent

    if nlu.intent == "weather_query":
        requested_day = nlu.slots.get("day")
        place = nlu.slots.get("place")
        said_there = bool(nlu.slots.get("there"))
        asked_cond = nlu.slots.get("condition")

        if not place and said_there:
            place = state.last_place
        if not place and state.last_place:
            place = state.last_place
        if not place:
            return ("Which city should I check the weather for?", state)

        state.last_place = place
        if requested_day:
            state.last_day = requested_day

        weather = get_weather(place)
        day_item = _pick_forecast_day(weather, requested_day or "today")
        if not day_item:
            return (f"Sorry, I couldn't find a forecast for {place}.", state)

        if asked_cond:
            actual = (day_item.get("weather") or "").lower()
            when = requested_day or "today"

            if asked_cond == "clear sky":
                yes = "clear" in actual
                return (f"{'Yes' if yes else 'No'}, it will {'be' if yes else 'not be'} sunny in {place} {when}.", state)

            if asked_cond == "rain":
                yes = "rain" in actual
                return (f"{'Yes' if yes else 'No'}, it will {'rain' if yes else 'not rain'} in {place} {when}.", state)

            if asked_cond == "snow":
                yes = "snow" in actual
                return (f"{'Yes' if yes else 'No'}, it will {'snow' if yes else 'not snow'} in {place} {when}.", state)

            if asked_cond == "clouds":
                yes = "cloud" in actual
                return (f"{'Yes' if yes else 'No'}, it will {'be cloudy' if yes else 'not be cloudy'} in {place} {when}.", state)

        return (_format_single_day(place, day_item), state)

    if nlu.intent == "calendar_next":
        events = _as_event_list(list_events())
        state.last_listed_events = events

        ev = _next_event(events)
        if not ev:
            return ("You have no upcoming appointments.", state)

        state.last_referenced_event_id = ev.get("id")
        return (
            f"Your next appointment is {ev.get('title')} at {ev.get('location')}, starting at {ev.get('start_time')}.",
            state,
        )

    if nlu.intent == "calendar_create":
        title = nlu.slots.get("title") or "New appointment"
        start_dt = _resolve_start_datetime_from_text(
            nlu.slots.get("day"),
            nlu.slots.get("date_text") or "",
        )
        if not start_dt:
            return ("I need a date to create the appointment.", state)

        evt = create_event(
            title=title,
            description="",
            start_time=start_dt.strftime("%Y-%m-%dT%H:%M"),
            end_time=(start_dt + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
            location="",
        )

        state.last_created_event_id = evt.get("id")
        state.last_referenced_event_id = evt.get("id")

        return (f"Okay, I created the appointment '{title}'.", state)

    if nlu.intent == "calendar_delete":
        eid = state.last_created_event_id or state.last_referenced_event_id
        if not eid:
            return ("Which appointment should I delete?", state)

        delete_event(eid)
        state.last_created_event_id = None
        state.last_referenced_event_id = None
        return ("Okay, I deleted that appointment.", state)

    if nlu.intent == "calendar_update":
        new_loc = _extract_new_location(nlu.slots.get("raw", text))
        if not new_loc:
            return ("What should I change it to?", state)

        eid = state.last_referenced_event_id or state.last_created_event_id
        if not eid:
            return ("Which appointment should I change?", state)

        update_event(eid, location=new_loc)
        return (f"Okay, I updated the location to {new_loc}.", state)
    
    if nlu.intent == "calendar_list":
        events = _as_event_list(list_events())
        state.last_listed_events = events

        if not events:
            return ("You have no appointments.", state)

        events_sorted = sorted(
            events,
            key=lambda e: _event_start_dt(e) or datetime.max
        )

        lines = []
        for e in events_sorted[:5]:
            lines.append(
                f"{e.get('title', 'Untitled')} starting at {e.get('start_time', 'unknown time')}."
            )

        if len(events_sorted) > 5:
            lines.append(f"And {len(events_sorted) - 5} more appointments.")

        return ("Here are your appointments: " + " ".join(lines), state)


    return ("Sorry, I didn't understand. You can ask about weather or manage appointments.", state)
