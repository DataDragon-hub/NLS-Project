from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, List

@dataclass
class DialogueState:

    last_place: Optional[str] = None
    last_day: Optional[str] = None

    last_created_event_id: Optional[str] = None
    last_referenced_event_id: Optional[str] = None
    last_listed_events: List[Dict[str, Any]] = field(default_factory=list)

    last_intent: Optional[str] = None
