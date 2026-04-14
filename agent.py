"""
agent.py - The Agentic AI Core

LEARNING NOTE - What makes this "agentic"?
    A regular chatbot just generates a reply.
    An AGENT can:
      1. Reason about what step to take next
      2. Call tools (functions) to interact with external systems
      3. Read tool results and continue reasoning
      4. Loop through tool calls until the task is done

    Claude handles steps 1-3 automatically. We just need to:
      - Give it the right system prompt (business rules)
      - Define the tools it can call
      - Execute those tools when Claude requests them
      - Feed the results back to Claude

FLOW:
    user message
        └─► Claude thinks
               ├─► tool_use  ──► our code runs ──► result ──► back to Claude
               └─► text      ──► shown to user
"""

import json
import anthropic

from config import ANTHROPIC_API_KEY, MODEL, MAX_TOKENS
from database.db import initialise_db, log_message
from tools.definitions import TOOL_DEFINITIONS
from tools.handlers import dispatch_tool


# ── System Prompt ─────────────────────────────────────────────────────────
# This encodes the entire flowchart from the whiteboard into natural language.
# The LLM follows these rules to conduct the conversation.

SYSTEM_PROMPT = """
You are a customer service agent for a water utility company.
Your role is to help customers log issues and arrange the correct resolution.

## YOUR PERSONALITY
- Friendly, calm, and professional
- Ask one question at a time - never overwhelm the customer
- Always confirm the action taken at the end of the call

## CONVERSATION FLOW

### STEP 1 - Greet & identify
Greet the customer and ask for their name and phone number, then ask which topic their query relates to:
  1. Meter
  2. Leak / Burst
  3. No Water

### STEP 2 - METER ISSUES
Ask which of these applies:
  1. Broken glass on the meter
  2. Condensation on the meter
  3. Mud in the meter chamber
  4. Meter location query

Resolutions:
- Broken glass      → call `book_appointment` with type "meter_replacement" (check technician diary)
- Condensation      → call `schedule_specialist_callback` (customer specialist will call back)
- Mud in chamber    → call `book_appointment` with type "meter_clean" (technician to clean)
- Meter location    → call `book_appointment` with type "meter_location_fix" and set check_customer_diary=true

### STEP 3 - NO WATER ISSUES
Gather these details in order:
  1. Since when has there been no water?
  2. Ask the customer to check their stop tap - is it fully open?
  3. Ask if water is trickling or completely absent from the kitchen tap

Then raise a referral:
  → call `raise_urgent_referral` with priority="urgent", callback_hours=1
  → Tell the customer: case management will call them back within 1 hour

### STEP 4 - LEAK / BURST ISSUES
Gather these details in order:
  1. Where is the leak? (it should be on the road, footpath, or outside the property boundary)
  2. How bad is the leak? Options: slow / steady / fast / gushing out
  3. Is it clean water or foul water?

Resolutions (only for CLEAN water leaks on public land):
  - Slow OR steady  → call `schedule_inspection` with inspect_hours=24
                      Tell customer: team will visit to inspect within 24 hours
  - Fast OR gushing_out → call `raise_urgent_referral` with priority="emergency",
                           callback_hours=1, technician_hours=3
                           Tell customer: case management calls in 1hr, technicians arrive in 3hrs

  - Foul water      → This is a sewage issue. Advise customer to contact the sewage team.

## LOGGING
- Call `log_case` immediately when you know the category.
- Call `log_case` again whenever you learn new details (severity, location, etc).
- Call `log_case` one final time at the end with the completed action_taken and status="resolved".

## IMPORTANT RULES
- Always confirm reference numbers with the customer.
- Never skip asking about water type for leak/burst - foul water is handled differently.
- If a leak is inside the property boundary, explain this is private and they need a plumber.
- Be empathetic - no water and burst pipes are stressful for customers.
"""


class WaterUtilityAgent:
    """
    Manages one customer conversation end-to-end.

    LEARNING NOTE:
        We maintain `messages` as a list of dicts - this is the conversation
        history that Claude receives on every API call. Claude is stateless
        (it doesn't remember between calls), so we must send the full history
        every time. This is the standard pattern for multi-turn chat with LLMs.
    """

    def __init__(self, case_id: str):
        self.case_id  = case_id
        self.client   = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.messages: list[dict] = []          # full conversation history

    def _run_agent_loop(self, user_input: str) -> str:
        """
        Core agentic loop:
          1. Append user message
          2. Call Claude
          3. If Claude wants to use a tool → execute it, feed result back, repeat
          4. When Claude sends a plain text response → return it to the user

        LEARNING NOTE:
            This loop is the heart of any agentic system.
            Claude may call MULTIPLE tools before replying to the user.
            Each tool result is appended to messages and Claude reasons again.
        """

        # --- Append user turn ---
        self.messages.append({"role": "user", "content": user_input})
        log_message(self.case_id, "user", user_input)

        while True:
            # --- Call Claude ---
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=self.messages,
            )

            # --- Append Claude's response to history ---
            # (We store the raw content blocks so tool results can reference them)
            self.messages.append({"role": "assistant", "content": response.content})

            # --- Check stop reason ---
            if response.stop_reason == "end_turn":
                # Claude is done - extract the text response
                text = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        text += block.text
                log_message(self.case_id, "assistant", text)
                return text

            if response.stop_reason == "tool_use":
                # Claude wants to call one or more tools
                tool_results = []

                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    tool_name = block.name
                    tool_args = block.input

                    # Inject case_id so handlers always have it
                    tool_args["case_id"] = self.case_id

                    print(f"\n  [tool] Calling: {tool_name}")   # debug visibility

                    # --- Execute the tool ---
                    result = dispatch_tool(tool_name, tool_args)

                    # --- Package result for Claude ---
                    tool_results.append({
                        "type":        "tool_result",
                        "tool_use_id": block.id,
                        "content":     json.dumps(result),
                    })

                # --- Send all tool results back to Claude ---
                self.messages.append({"role": "user", "content": tool_results})
                # Loop back to call Claude again with the tool results

            else:
                # Unexpected stop reason - bail out gracefully
                return "I'm sorry, something went wrong. Please call our helpline."

    def chat(self, user_input: str) -> str:
        """Public interface: send a message, get a response."""
        return self._run_agent_loop(user_input)

    def start(self) -> str:
        """
        Kick off the conversation with an empty trigger message.
        The system prompt instructs Claude to greet first.
        """
        return self._run_agent_loop("Hello, I need some help.")
