"""
main.py - CLI Entry Point

LEARNING NOTE:
    This is the "thin" entry point. It:
      1. Validates configuration
      2. Initialises the database
      3. Creates an agent instance per call
      4. Runs the conversation loop in the terminal

    Keeping main.py thin means you can easily swap the UI layer:
    replace this file with a FastAPI app or a Streamlit UI
    without touching any business logic.

HOW TO RUN:
    python main.py

    To view all logged cases afterwards:
    python main.py --view-cases
"""

import sys
import uuid
import argparse
import subprocess
subprocess.check_call([sys.executable, "-m", "pip", "install", "tabulate"])

#
# from tabulate import tabulate    

from config import ANTHROPIC_API_KEY, DATABASE_PATH
from database.db import initialise_db, get_all_cases
from agent import WaterUtilityAgent


# ── ANSI colour helpers (make terminal output readable) ───────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    CYAN   = "\033[96m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    RED    = "\033[91m"
    GREY   = "\033[90m"


def banner() -> None:
    print(f"""
{C.CYAN}{C.BOLD}╔══════════════════════════════════════════════════╗
║      Water Utility Customer Service Bot          ║
║      Powered by Claude Agentic AI                ║
╚══════════════════════════════════════════════════╝{C.RESET}
Type  {C.YELLOW}quit{C.RESET} or {C.YELLOW}exit{C.RESET}  at any time to end the call.
""")


def view_cases() -> None:
    """Pretty-print all logged cases from the database."""
    cases = get_all_cases()
    if not cases:
        print("No cases logged yet.")
        return

    headers = ["Case ID", "Created", "Name", "Phone", "Category", "Action", "Status"]
    rows = [
        [
            c["case_id"],
            c["created_at"][:16],          # trim to minute precision
            c["customer_name"] or "-",
            c["phone_number"]  or "-",
            c["category"]      or "-",
            c["action_taken"]  or "-",
            c["status"],
        ]
        for c in cases
    ]
    print(f"\n{C.BOLD}All Customer Cases{C.RESET}")
    print(tabulate(rows, headers=headers, tablefmt="rounded_outline"))
    print(f"\nDatabase: {DATABASE_PATH}\n")


def run_conversation() -> None:
    """Run one customer service call in the terminal."""

    if not ANTHROPIC_API_KEY:
        print(f"{C.RED}ERROR: ANTHROPIC_API_KEY not set.{C.RESET}")
        print("Copy .env.example to .env and add your key.")
        sys.exit(1)

    # Each call gets a fresh case ID
    case_id = f"CASE-{uuid.uuid4().hex[:8].upper()}"
    print(f"{C.GREY}Case ID: {case_id}{C.RESET}\n")

    # Initialise DB and agent
    initialise_db()
    agent = WaterUtilityAgent(case_id=case_id)

    # Let Claude send the first greeting
    print(f"{C.GREEN}Agent:{C.RESET} ", end="", flush=True)
    greeting = agent.start()
    print(greeting)

    # ── Conversation loop ─────────────────────────────────────────────────
    while True:
        try:
            user_input = input(f"\n{C.CYAN}You:{C.RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n\n{C.YELLOW}Call ended.{C.RESET}")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "bye", "goodbye"}:
            print(f"\n{C.GREEN}Agent:{C.RESET} Thank you for calling. Goodbye!")
            break

        # Send to agent and print response
        response = agent.chat(user_input)
        print(f"\n{C.GREEN}Agent:{C.RESET} {response}")

    print(f"\n{C.GREY}Case {case_id} logged to {DATABASE_PATH}{C.RESET}\n")


# ── Entry point ───────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Water Utility Customer Service Bot")
    parser.add_argument(
        "--view-cases",
        action="store_true",
        help="Display all logged cases from the database",
    )
    args = parser.parse_args()

    banner()

    if args.view_cases:
        initialise_db()
        view_cases()
    else:
        run_conversation()


if __name__ == "__main__":
    main()
