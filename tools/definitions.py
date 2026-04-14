"""
tools/definitions.py - Tool schemas sent to Claude

LEARNING NOTE:
    Claude's tool-use (function-calling) works like this:
      1. You describe tools as JSON schemas in the API request.
      2. Claude decides WHEN to call a tool based on the conversation.
      3. Claude returns a tool_use block with name + arguments.
      4. Your code executes the real function and sends results back.
      5. Claude reads the result and continues the conversation.

    This is what makes it "agentic" - the model autonomously decides
    which tool to call and when, rather than you hard-coding every branch.
"""

TOOL_DEFINITIONS = [
    # ── 1. Log / update the case record ──────────────────────────────────
    {
        "name": "log_case",
        "description": (
            "Create or update the customer's case record in the database. "
            "Call this as soon as you learn any new detail (category, severity, etc). "
            "Call it again at the end of the conversation to finalise the record."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id":       {"type": "string",  "description": "The unique case ID (provided at conversation start)"},
                "customer_name": {"type": "string",  "description": "Customer's full name if provided"},
                "phone_number":  {"type": "string",  "description": "Customer's callback phone number if provided"},
                "category":      {
                    "type": "string",
                    "enum": ["meter", "no_water", "leak_burst"],
                    "description": "The top-level issue category",
                },
                "sub_category":  {"type": "string",  "description": "Specific sub-issue, e.g. 'broken_glass', 'condensation', 'mud_in_chamber', 'meter_location'"},
                "severity":      {
                    "type": "string",
                    "enum": ["slow", "steady", "fast", "gushing_out"],
                    "description": "Leak severity (only for leak_burst category)",
                },
                "water_type":    {
                    "type": "string",
                    "enum": ["clean", "foul"],
                    "description": "Type of water involved in the leak",
                },
                "location":      {"type": "string",  "description": "Where the issue is located"},
                "action_taken":  {
                    "type": "string",
                    "enum": ["book_appointment", "specialist_callback", "urgent_referral", "inspect_24hrs", "emergency_dispatch"],
                    "description": "The resolution action taken",
                },
                "status":        {
                    "type": "string",
                    "enum": ["open", "pending", "resolved", "escalated"],
                    "description": "Current status of the case",
                },
                "notes":         {"type": "string",  "description": "Any additional notes from the conversation"},
            },
            "required": ["case_id"],
        },
    },

    # ── 2. Book a technician appointment ─────────────────────────────────
    {
        "name": "book_appointment",
        "description": (
            "Book a technician appointment. Used for meter issues such as: "
            "broken glass (meter replacement), mud in meter chamber (clean), "
            "or meter location queries. Checks technician diary and optionally "
            "the customer's diary."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id":          {"type": "string", "description": "Case ID to link the appointment"},
                "appointment_type": {
                    "type": "string",
                    "enum": ["meter_replacement", "meter_clean", "meter_location_fix", "general"],
                    "description": "Type of appointment to book",
                },
                "check_customer_diary": {
                    "type": "boolean",
                    "description": "True if you need to check the customer's diary as well (e.g. meter location fix)",
                    "default": False,
                },
                "notes": {"type": "string", "description": "Extra info for the technician"},
            },
            "required": ["case_id", "appointment_type"],
        },
    },

    # ── 3. Raise an urgent referral ───────────────────────────────────────
    {
        "name": "raise_urgent_referral",
        "description": (
            "Raise an urgent referral to case management. "
            "Use for: (a) No-water issues - customer gets callback in 1 hour. "
            "(b) Clean water leaks that are fast/gushing - customer gets callback "
            "in 1 hour and technicians arrive within 3 hours."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id":         {"type": "string",  "description": "Case ID"},
                "referral_reason": {"type": "string",  "description": "Reason for the referral"},
                "priority": {
                    "type": "string",
                    "enum": ["normal", "urgent", "emergency"],
                    "description": "urgent = 1hr callback; emergency = 1hr callback + technicians in 3hrs",
                },
                "callback_hours":      {"type": "integer", "description": "Hours until customer callback"},
                "technician_hours":    {"type": "integer", "description": "Hours until technician arrives (emergency only)"},
            },
            "required": ["case_id", "referral_reason", "priority"],
        },
    },

    # ── 4. Schedule a specialist callback ─────────────────────────────────
    {
        "name": "schedule_specialist_callback",
        "description": (
            "Schedule a callback from a customer specialist. "
            "Used for meter condensation issues where a specialist needs "
            "to call the customer back."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id":    {"type": "string", "description": "Case ID"},
                "reason":     {"type": "string", "description": "Reason for specialist callback"},
                "notes":      {"type": "string", "description": "Any notes for the specialist"},
            },
            "required": ["case_id", "reason"],
        },
    },

    # ── 5. Schedule a 24hr inspection ─────────────────────────────────────
    {
        "name": "schedule_inspection",
        "description": (
            "Schedule a 24-hour inspection visit. "
            "Used when a clean water leak is slow or steady - "
            "the team will visit to inspect within 24 hours."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id":     {"type": "string",  "description": "Case ID"},
                "inspect_hours": {"type": "integer", "description": "Hours until inspection (default 24)", "default": 24},
                "notes":       {"type": "string",  "description": "Any notes for the inspection team"},
            },
            "required": ["case_id"],
        },
    },
]
