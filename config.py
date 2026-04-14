"""
config.py - Central configuration for the Water Utility Chatbot

LEARNING NOTE:
    Keeping config separate from logic means you can change API keys,
    model versions, or database paths without touching business logic.
    python-dotenv loads your .env file so secrets never live in code.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Anthropic / Claude ─────────────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
MODEL: str = "claude-opus-4-6"          # Latest frontier model
MAX_TOKENS: int = 1024                  # Max tokens per response

# ── Database ───────────────────────────────────────────────────────────────
DATABASE_PATH: str = "logs/customer_cases.db"

# ── Business Rules (pulled from the flowchart) ─────────────────────────────
BUSINESS_RULES = {
    "no_water": {
        "callback_window_hours": 1,
        "callback_source": "case management",
    },
    "leak_burst": {
        "slow_steady_inspect_hours": 24,
        "fast_gushing_callback_hours": 1,
        "fast_gushing_technician_hours": 3,
    },
}
