"""
models.py - Pydantic data models for the Water Utility Chatbot

LEARNING NOTE:
    Pydantic models give you:
      - Automatic type validation
      - Easy serialisation to/from dict or JSON
      - Clear documentation of what data looks like

    Think of a model as a smart, self-validating dataclass.
"""

import uuid
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


# ── Enums / Literals (valid values) ───────────────────────────────────────
CategoryType    = Literal["meter", "no_water", "leak_burst"]
SeverityType    = Literal["slow", "steady", "fast", "gushing_out"]
WaterType       = Literal["clean", "foul"]
ActionType      = Literal[
    "book_appointment",
    "specialist_callback",
    "urgent_referral",
    "inspect_24hrs",
    "emergency_dispatch",
]


class CustomerCase(BaseModel):
    """
    Represents one customer interaction / case logged in the database.

    Every field maps to what the agent extracts during the conversation.
    Optional fields stay None until the agent gathers that information.
    """
    case_id:       str            = Field(default_factory=lambda: f"CASE-{uuid.uuid4().hex[:8].upper()}")
    created_at:    str            = Field(default_factory=lambda: datetime.now().isoformat())

    # Customer details
    customer_name: Optional[str]  = None
    phone_number:  Optional[str]  = None

    # Issue classification
    category:      Optional[CategoryType]  = None   # meter | no_water | leak_burst
    sub_category:  Optional[str]           = None   # e.g. "broken_glass", "condensation"
    severity:      Optional[SeverityType]  = None   # for leaks
    water_type:    Optional[WaterType]     = None   # clean | foul
    location:      Optional[str]           = None   # where the issue is

    # Resolution
    action_taken:  Optional[ActionType]    = None
    status:        str                     = "open"
    notes:         Optional[str]           = None


class AppointmentRequest(BaseModel):
    """Passed to the book_appointment tool."""
    case_id:           str
    appointment_type:  str                  # e.g. "meter_replacement"
    check_technician:  bool = True
    check_customer:    bool = False          # True when customer diary also needed
    notes:             Optional[str] = None


class ReferralRequest(BaseModel):
    """Passed to the raise_urgent_referral tool."""
    case_id:         str
    referral_reason: str
    priority:        Literal["normal", "urgent", "emergency"] = "normal"
    callback_hours:  int = 1
