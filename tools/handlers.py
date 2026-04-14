"""
tools/handlers.py - Tool execution functions

LEARNING NOTE:
    These functions are called by the agent when Claude decides to use a tool.
    In this project they simulate real backend actions (diary systems, CRM, etc).

    In production you would replace the simulated logic with real API calls:
      - book_appointment  → call your scheduling / field-service API
      - raise_urgent_referral → call your CRM / ticketing API
      - log_case          → already writes to a real SQLite DB

    The function signature is always:
        def handle_<tool_name>(args: dict, case_id: str) -> dict
    returning a dict that Claude can read and relay to the customer.
"""

import uuid
from datetime import datetime, timedelta
from database.db import upsert_case, log_tool_call, get_case


# ── helpers ───────────────────────────────────────────────────────────────

def _now_plus(hours: int) -> str:
    """Return a human-readable future time string."""
    future = datetime.now() + timedelta(hours=hours)
    return future.strftime("%d %b %Y at %H:%M")


# ── tool handlers ─────────────────────────────────────────────────────────

def handle_log_case(args: dict) -> dict:
    """
    Persist case details to the database.
    This is called frequently throughout the conversation to keep the
    record up to date as the agent learns new information.
    """
    # Ensure created_at is present for new records
    args.setdefault("created_at", datetime.now().isoformat())
    args.setdefault("status", "open")

    # Columns the DB expects
    db_record = {
        "case_id":       args.get("case_id"),
        "created_at":    args.get("created_at"),
        "customer_name": args.get("customer_name"),
        "phone_number":  args.get("phone_number"),
        "category":      args.get("category"),
        "sub_category":  args.get("sub_category"),
        "severity":      args.get("severity"),
        "water_type":    args.get("water_type"),
        "location":      args.get("location"),
        "action_taken":  args.get("action_taken"),
        "status":        args.get("status", "open"),
        "notes":         args.get("notes"),
    }

    upsert_case(db_record)

    result = {
        "success": True,
        "message": f"Case {args['case_id']} has been logged/updated in the system.",
        "case_id": args["case_id"],
    }
    log_tool_call(args["case_id"], "log_case", args, result)
    return result


def handle_book_appointment(args: dict) -> dict:
    """
    Simulate booking a technician appointment.

    Real implementation would call a field-service management API
    (e.g., ServiceMax, Microsoft Field Service, or a custom API).
    """
    type_map = {
        "meter_replacement":   "Meter Replacement",
        "meter_clean":         "Meter Chamber Clean",
        "meter_location_fix":  "Meter Location Investigation",
        "general":             "General Technician Visit",
    }

    appt_type   = type_map.get(args.get("appointment_type", "general"), "General Visit")
    ref_number  = f"APT-{uuid.uuid4().hex[:6].upper()}"

    # Simulate checking diaries
    diary_note = "Technician diary checked."
    if args.get("check_customer_diary"):
        diary_note += " Customer diary also checked."

    result = {
        "success":          True,
        "appointment_ref":  ref_number,
        "appointment_type": appt_type,
        "diary_checked":    diary_note,
        "message": (
            f"Appointment booked successfully. Reference: {ref_number}. "
            f"Type: {appt_type}. {diary_note} "
            f"The customer will receive a confirmation shortly."
        ),
    }

    log_tool_call(args["case_id"], "book_appointment", args, result)
    return result


def handle_raise_urgent_referral(args: dict) -> dict:
    """
    Simulate raising an urgent referral to case management.

    Real implementation would create a ticket in your CRM
    (Salesforce, Zendesk, Jira Service Desk, etc.)
    """
    ref_number     = f"REF-{uuid.uuid4().hex[:6].upper()}"
    priority       = args.get("priority", "urgent")
    callback_hours = args.get("callback_hours", 1)
    tech_hours     = args.get("technician_hours")

    callback_time  = _now_plus(callback_hours)

    message = (
        f"Urgent referral raised. Reference: {ref_number}. "
        f"Priority: {priority.upper()}. "
        f"Case management will call the customer back by {callback_time}."
    )

    if tech_hours:
        tech_time = _now_plus(tech_hours)
        message += f" Technicians will be on site by {tech_time}."

    result = {
        "success":       True,
        "referral_ref":  ref_number,
        "priority":      priority,
        "callback_by":   callback_time,
        "technician_by": _now_plus(tech_hours) if tech_hours else None,
        "message":       message,
    }

    log_tool_call(args["case_id"], "raise_urgent_referral", args, result)
    return result


def handle_schedule_specialist_callback(args: dict) -> dict:
    """
    Simulate scheduling a specialist callback (used for condensation on meter).
    """
    ref_number = f"CB-{uuid.uuid4().hex[:6].upper()}"

    result = {
        "success":      True,
        "callback_ref": ref_number,
        "message": (
            f"Specialist callback scheduled. Reference: {ref_number}. "
            f"A customer specialist will contact the customer shortly."
        ),
    }

    log_tool_call(args["case_id"], "schedule_specialist_callback", args, result)
    return result


def handle_schedule_inspection(args: dict) -> dict:
    """
    Simulate scheduling a 24-hour inspection (used for slow/steady clean leaks).
    """
    hours       = args.get("inspect_hours", 24)
    inspect_by  = _now_plus(hours)
    ref_number  = f"INS-{uuid.uuid4().hex[:6].upper()}"

    result = {
        "success":     True,
        "inspect_ref": ref_number,
        "inspect_by":  inspect_by,
        "message": (
            f"Inspection scheduled. Reference: {ref_number}. "
            f"Our team will visit to inspect the leak by {inspect_by} (within {hours} hours)."
        ),
    }

    log_tool_call(args["case_id"], "schedule_inspection", args, result)
    return result


# ── dispatcher ────────────────────────────────────────────────────────────

TOOL_HANDLERS = {
    "log_case":                    handle_log_case,
    "book_appointment":            handle_book_appointment,
    "raise_urgent_referral":       handle_raise_urgent_referral,
    "schedule_specialist_callback": handle_schedule_specialist_callback,
    "schedule_inspection":         handle_schedule_inspection,
}


def dispatch_tool(tool_name: str, tool_args: dict) -> dict:
    """
    Route a tool call to the correct handler function.

    LEARNING NOTE:
        Using a dict as a dispatcher (TOOL_HANDLERS) is cleaner than
        a long if/elif chain and makes it easy to add new tools.
    """
    handler = TOOL_HANDLERS.get(tool_name)
    if not handler:
        return {"success": False, "error": f"Unknown tool: {tool_name}"}
    return handler(tool_args)
