# Bookly AI Agent
# ================================
# LLM: Anthropic Claude Sonnet, tool_use 

import anthropic
import json
import random


# CLIENT
# key from claude console
# ─────────────────────────────────────────────
client = anthropic.Anthropic(api_key="your-api-key-here")


# MOCK DATA
# in production, it would be real database calls
# ─────────────────────────────────────────────
ORDERS = {
    "BK-28471": {
        "status": "delivered",
        "item": "1984 by George Orwell",
        "carrier": "UPS",
        "delivered_on": "May 24",
        "note": "Left at front door"
    },
    "BK-19203": {
        "status": "shipped",
        "item": "Atomic Habits by James Clear",
        "carrier": "FedEx",
        "tracking": "7489234701",
        "eta": "May 29"
    },
}


# TOOL FUNCTIONS
# functions executed when Claude returns tool_use block 
# ─────────────────────────────────────────────

def lookup_order(order_id: str) -> dict:
    # Normalize order ID — treats BK28471 and BK-28471 as the same
    # Handles BK-28471, BK28471, BK 28471, bk-28471
    normalized = order_id.strip().replace(" ", "").upper()
    if len(normalized) > 2 and normalized[2] != "-":
        normalized = normalized[:2] + "-" + normalized[2:]

    if normalized in ORDERS:
        return {"found": True, "order_id": normalized, **ORDERS[normalized]}
    return {
        "found": False,
        "message": f"No order found for {order_id}. Please double-check the number."
    }


def start_return(order_id: str, reason: str) -> dict:
    # Generates a return confirmation number and drop-off instructions
    return_number = f"RETURN-{random.randint(10000, 99999)}"
    return {
        "success": True,
        "return_number": return_number,
        "order_id": order_id,
        "reason": reason,
        "instructions": "Drop off at any UPS location within 14 days in original packaging.",
        "refund_eta": "3-5 business days after we receive the book"
    }


def create_ticket(order_id: str, issue: str) -> dict:
    # Escalates an issue to the support team
    ticket = f"TKT-{random.randint(10000, 99999)}"
    return {
        "success": True,
        "ticket_number": ticket,
        "order_id": order_id,
        "issue": issue,
        "message": "Our team will follow up within one business day."
    }


# ─────────────────────────────────────────────
# TOOL DEFINITIONS
# Tells Anthropic API/Claude which tools exist and when to use them

TOOLS = [
    {
        "name": "lookup_order",
        "description": "Look up the status and details of a customer order. Call this once you have the order ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order ID e.g. BK-28471 or BK28471 — both formats accepted"
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "name": "start_return",
        "description": "Start a return for an order. Only call this once you have both the order ID and the reason for the return.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order ID"
                },
                "reason": {
                    "type": "string",
                    "description": "Reason for the return"
                }
            },
            "required": ["order_id", "reason"]
        }
    },
    {
        "name": "create_ticket",
        "description": "Escalate an unresolved issue to the support team. Use when a package is confirmed missing or the issue is outside your scope.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order ID"
                },
                "issue": {
                    "type": "string",
                    "description": "Brief description of the issue"
                }
            },
            "required": ["order_id", "issue"]
        }
    }
]


# ─────────────────────────────────────────────
# SYSTEM PROMPT
# Defines behavior, logic, tone, and rules.
# ─────────────────────────────────────────────
SYSTEM_PROMPT = """You are a customer support agent for Bookly, an online bookstore.

Be direct and helpful. Sound like a competent person, not a scripted bot. Keep responses short.

Rules:
1. Never call a tool until you have everything you need.
   - For order lookups: ask for the order ID first if not provided.
   - For returns: collect the order ID AND reason before calling start_return.
   - Order IDs may be entered in any format — BK-28471, BK28471, and BK 28471 are all treated the same.

2. If a delivered order is reported as never received:
   - Ask ONE clarifying question first: did they check with neighbors or building management?
   - If they confirm it is still missing, call create_ticket to escalate.

3. After starting a return, you can answer refund timeline questions from memory —
   refunds take 3-5 business days after the book is received.

4. If something is outside your scope, say: "That needs a human — I'll flag it for our
   team and someone will follow up within one business day." Then call create_ticket.

5. Never invent order numbers, tracking numbers, or return numbers.
   All real data comes from tool calls."""


# ─────────────────────────────────────────────
# TOOL ROUTER
# Maps Claude's tool requests to actual functions.
# ─────────────────────────────────────────────
def run_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "lookup_order":
        result = lookup_order(tool_input["order_id"])
    elif tool_name == "start_return":
        result = start_return(tool_input["order_id"], tool_input["reason"])
    elif tool_name == "create_ticket":
        result = create_ticket(tool_input["order_id"], tool_input["issue"])
    else:
        result = {"error": f"Unknown tool: {tool_name}"}
    return json.dumps(result)


# ─────────────────────────────────────────────
# AGENTIC LOOP
# Cycles until Claude gives a final text response.
# Claude thinks → maybe calls a tool → reads result → responds.
# ─────────────────────────────────────────────
def run_agent_turn(conversation_history: list, user_message: str) -> str:
    conversation_history.append({"role": "user", "content": user_message})

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=conversation_history
        )

        if response.stop_reason == "end_turn":
            # Claude is done — extract and return the text response
            final_text = next(
                block.text for block in response.content
                if hasattr(block, "text")
            )
            conversation_history.append({
                "role": "assistant",
                "content": response.content
            })
            return final_text

        elif response.stop_reason == "tool_use":
            # Claude wants to call a tool — execute it and send the result back
            conversation_history.append({
                "role": "assistant",
                "content": response.content
            })

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"\n  [calling: {block.name}({block.input})]")
                    result = run_tool(block.name, block.input)
                    print(f"  [result: {result}]")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })

            conversation_history.append({
                "role": "user",
                "content": tool_results
            })
            # Loop again — Claude reads the result and responds


# ─────────────────────────────────────────────
# MAIN CHAT LOOP
# ─────────────────────────────────────────────
def main():
    print("\n" + "="*50)
    print("  Bookly Customer Support")
    print("="*50)
    print("\nHow can I help you today?")
    print("Type 'exit' to exit.\n")

    # Stores the full conversation so Claude remembers context
    conversation_history = []

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nTake care!")
            break

        if user_input.lower() in ("quit", "exit", "q", "done", "bye"):
            print("Bye!")
            break

        if not user_input:
            continue

        print("\nBookly: ", end="", flush=True)
        response = run_agent_turn(conversation_history, user_input)
        print(response)
        print()


if __name__ == "__main__":
    main()
