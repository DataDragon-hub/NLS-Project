from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Optional

DAYS = [
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "today", "tomorrow"
]

WEATHER_KEYWORDS = [
    "weather", "rain", "raining", "snow", "snowing", "mist", "fog", "cloud", "cloudy",
    "sun", "sunny", "clear", "storm", "thunder", "wind", "windy"
]


@dataclass
class NLUResult:
    intent: str
    slots: Dict[str, Any]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _extract_day(text: str) -> Optional[str]:
    for d in DAYS:
        if re.search(rf"\b{d}\b", text):
            return d
    return None


def _extract_place(text: str) -> Optional[str]:
    """
    Very simple place extraction.
    Supports: "in Frankfurt", "for Frankfurt", "at Frankfurt"
    """
   # m = re.search(r"\b(?:in|for|at)\s+([a-zA-Z\- ]+)\b", text)
    m = re.search(r"\b(?:in|for|at|on)\s+([a-zA-Z\- ]+)\b", text)

    if not m:
        return None

    place = m.group(1).strip()

    for d in DAYS:
        place = re.sub(rf"\b{d}\b.*$", "", place).strip()

    place = re.sub(r"[?.!].*$", "", place).strip()

    return place.title() if place else None


def _extract_condition(text: str) -> Optional[str]:
    """
    Maps user wording to something comparable to the API labels.
    We keep it simple and mainly use it for yes/no questions like:
    "Is it sunny there tomorrow?"
    """
    if re.search(r"\b(sunny|sun|clear)\b", text):
        return "clear sky"

    if re.search(r"\b(rain|raining|shower)\b", text):
        return "rain"

    if re.search(r"\b(snow|snowing)\b", text):
        return "snow"

    if re.search(r"\bmist\b|\bfog\b", text):
        return "mist"

    if re.search(r"\bcloud\b|\bcloudy\b", text):
        return "clouds"

    if re.search(r"\b(thunder|storm|thunderstorm)\b", text):
        return "thunderstorm"

    return None


def _looks_like_weather(text: str) -> bool:
    return any(re.search(rf"\b{k}\b", text) for k in WEATHER_KEYWORDS) or ("weather" in text)


def parse(text: str) -> NLUResult:
    t = _norm(text)

    if _looks_like_weather(t):
        day = _extract_day(t)
        place = _extract_place(t)
        there = bool(re.search(r"\bthere\b", t))
        condition = _extract_condition(t)

        return NLUResult(
            intent="weather_query",
            slots={
                "day": day,
                "place": place,
                "there": there,
                "condition": condition,   
            },
        )

    if re.search(r"\b(next appointment|next meeting|next event)\b", t) or re.search(
        r"\bwhere is my next appointment\b", t
    ):
        return NLUResult(intent="calendar_next", slots={})

    if re.search(r"\b(add|create|schedule|set|book|make|plan|have)\b", t) and re.search(r"\b(appointment|event|meeting)\b", t):
        title = None
        m = re.search(r"\b(?:titled|called|named)\s+(.+?)(?:\bfor\b|$)", t)
        if m:
            title = m.group(1).strip(" .")

        day = _extract_day(t)
        mdate = re.search(r"\bfor\s+(.+)$", t)
        date_text = mdate.group(1).strip() if mdate else None

        return NLUResult(
            intent="calendar_create",
            slots={"title": title, "day": day, "date_text": date_text},
        )

    if re.search(r"\b(delete|remove|cancel)\b", t) and re.search(r"\b(appointment|event|meeting)\b", t):
        prev = bool(re.search(r"\b(previous|previously created|that)\b", t))
        return NLUResult(intent="calendar_delete", slots={"previous": prev})

    if re.search(r"\b(change|update|move|edit)\b", t) and re.search(r"\b(appointment|event|meeting)\b", t):
        day = _extract_day(t)
        place = _extract_place(t)
        return NLUResult(intent="calendar_update", slots={"day": day, "place": place, "raw": t})
    
    if re.search(r"\b(list|show)\b", t) and re.search(r"\b(all|my)\b", t) and re.search(r"\b(appointments|events|meetings)\b", t):
        return NLUResult(intent="calendar_list", slots={})

    if re.search(r"\bwhat\b", t) and re.search(r"\b(appointments|events|meetings)\b", t) and re.search(r"\b(do i have|are there)\b", t):
        return NLUResult(intent="calendar_list", slots={})


    return NLUResult(intent="unknown", slots={})
