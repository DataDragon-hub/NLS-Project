from __future__ import annotations

import requests
from typing import Any, Dict, List, Optional

from ..utils.log_utils import setup_logger
from ..helpers.config import CALENDAR_ID

logger = setup_logger()

CALENDAR_API_URL = "https://api.responsible-nlp.net/calendar.php"
CAL_ID_PARAM_NAME = "calenderid"  


def _with_calendar_id(params: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """
    Helper: ensure the calendar ID is always included in the query parameters.
    """
    if params is None:
        params = {}
    params[CAL_ID_PARAM_NAME] = CALENDAR_ID
    return params


def create_event(
    title: str,
    description: str,
    start_time: str,
    end_time: str,
    location: str,
) -> Dict[str, Any]:
    """
    Create a calendar entry via POST.
    Time format: 'YYYY-MM-DDTHH:MM'
    """
    payload = {
        "title": title,
        "description": description,
        "start_time": start_time,
        "end_time": end_time,
        "location": location,
    }
    logger.info(f"Creating calendar event: {title!r}")
    resp = requests.post(
        CALENDAR_API_URL,
        params=_with_calendar_id(),
        json=payload,
    )
    resp.raise_for_status()
    return resp.json()


def list_events() -> List[Dict[str, Any]]:
    """
    List all calendar entries via GET.
    """
    logger.info("Listing all calendar events")
    resp = requests.get(
        CALENDAR_API_URL,
        params=_with_calendar_id(),
    )
    resp.raise_for_status()
    return resp.json()


def get_event(event_id: int) -> Dict[str, Any]:
    """
    Get a single event by ID via GET.
    """
    logger.info(f"Getting calendar event id={event_id}")
    params = _with_calendar_id({"id": event_id})
    resp = requests.get(CALENDAR_API_URL, params=params)
    resp.raise_for_status()
    return resp.json()


def update_event(event_id: int, **fields: Any) -> Dict[str, Any]:
    """
    Update fields of an existing event via PUT.
    Example: update_event(1, title="New title", location="Room 15")
    """
    logger.info(f"Updating calendar event id={event_id} with {fields}")
    params = _with_calendar_id({"id": event_id})
    resp = requests.put(CALENDAR_API_URL, params=params, json=fields)
    resp.raise_for_status()
    return resp.json()


def delete_event(event_id: int) -> Optional[Dict[str, Any]]:
    """
    Delete an event via DELETE.
    """
    logger.info(f"Deleting calendar event id={event_id}")
    params = _with_calendar_id({"id": event_id})
    resp = requests.delete(CALENDAR_API_URL, params=params)
    try:
        resp.raise_for_status()
        return resp.json()
    except ValueError:
        return None
