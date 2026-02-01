from __future__ import annotations

import requests
from typing import Dict, Any

from ..utils.log_utils import setup_logger

logger = setup_logger()

WEATHER_API_URL = "https://api.responsible-nlp.net/weather.php"


def get_weather(place: str) -> Dict[str, Any]:
    """
    Call the weather API with a given place.
    Returns the JSON response as a dict.
    """
    logger.info(f"Requesting weather for place='{place}'")
    resp = requests.post(WEATHER_API_URL, data={"place": place})
    resp.raise_for_status()
    data = resp.json()
    logger.info(f"Weather API response keys: {list(data.keys())}")
    return data


def pretty_print_forecast(weather: Dict[str, Any]) -> str:
    """
    Turn the JSON forecast into a nice human-readable string
    that you can later feed to TTS.
    """
    place = weather.get("place", "unknown place")
    forecast = weather.get("forecast", [])
    lines = [f"Weather forecast for {place}:"]
    for day_info in forecast:
        day = day_info.get("day", "unknown day")
        temp = day_info.get("temperature", {})
        tmin = temp.get("min", "?")
        tmax = temp.get("max", "?")
        cond = day_info.get("weather", "unknown")
        lines.append(f"- {day}: {cond}, between {tmin} and {tmax} degrees.")
    return "\n".join(lines)
