from __future__ import annotations

from ..services.weather_service import get_weather, pretty_print_forecast
from ..services.calendar_service import (
    create_event,
    list_events,
    get_event,
    update_event,
    delete_event,
)


def demo_weather():
    place = input("Enter a place for weather (e.g. 'Marburg'): ")
    weather = get_weather(place)
    print(pretty_print_forecast(weather))


def demo_calendar():
    print("Creating a demo event...")
    evt = create_event(
        title="Meeting with team",
        description="Discuss project",
        start_time="2025-11-03T09:00",
        end_time="2025-11-03T10:00",
        location="Room 12",
    )
    print("Created:", evt)

    print("\nListing events:")
    events = list_events()
    print(events)

    event_id = evt.get("id")
    if event_id is not None:
        print(f"\nGetting event id={event_id}")
        print(get_event(event_id))

        print(f"\nUpdating event id={event_id}")
        updated = update_event(event_id, location="Room 15")
        print("Updated:", updated)

        print(f"\nDeleting event id={event_id}")
        delete_resp = delete_event(event_id)
        print("Delete response:", delete_resp)


if __name__ == "__main__":
    print("1) Test Weather API")
    print("2) Test Calendar API")
    choice = input("Choose (1/2): ").strip()

    if choice == "1":
        demo_weather()
    elif choice == "2":
        demo_calendar()
    else:
        print("Invalid choice.")
