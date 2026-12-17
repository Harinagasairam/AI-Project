import json
import os
from openai import OpenAI
from sqlalchemy.orm import Session
from agent_tools import (
    get_customer,
    find_customer_by_name,
    get_pending_orders,
    prepare_followup_email,
)

SYSTEM_PROMPT = """
You are an enterprise customer-support assistant.
Use the provided tools to retrieve customer and order facts.
Never invent customer records, order IDs, statuses, or email addresses.
If the user gives a customer name, search for that name first.
If multiple customers match, ask the user to clarify.
For pending orders, retrieve the customer's actual pending orders.
You may prepare a follow-up email draft, but it must be saved for human
approval. Never claim that an email was sent. Do not perform actions
outside the tools provided. Be concise and explain what you found.
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "find_customer_by_name",
            "description": "Search customers by their name.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer",
            "description": "Get a customer by numeric customer ID.",
            "parameters": {
                "type": "object",
                "properties": {"customer_id": {"type": "integer"}},
                "required": ["customer_id"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_pending_orders",
            "description": "Get pending orders for a customer ID.",
            "parameters": {
                "type": "object",
                "properties": {"customer_id": {"type": "integer"}},
                "required": ["customer_id"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "prepare_followup_email",
            "description": "Create an email draft for an order and save it for human approval. Does not send email.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "integer"}},
                "required": ["order_id"],
                "additionalProperties": False
            }
        }
    }
]

def run_tool(db: Session, name: str, arguments: dict):
    allowed = {
        "find_customer_by_name": lambda: find_customer_by_name(db, arguments["name"]),
        "get_customer": lambda: get_customer(db, arguments["customer_id"]),
        "get_pending_orders": lambda: get_pending_orders(db, arguments["customer_id"]),
        "prepare_followup_email": lambda: prepare_followup_email(db, arguments["order_id"]),
    }
    if name not in allowed:
        return {"error": "Tool is not allowed."}
    try:
        return allowed[name]()
    except (KeyError, TypeError, ValueError):
        return {"error": "Invalid arguments supplied to tool."}

def ask_agent(db: Session, user_message: str):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {
            "reply": "The AI API key is not configured. Add OPENAI_API_KEY to backend/.env and restart the server.",
            "tool_calls": []
        }

    client = OpenAI(api_key=api_key)
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]
    tool_log = []

    # Limit the number of tool rounds to avoid endless loops.
    for _ in range(5):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto"
        )
        assistant_message = response.choices[0].message
        messages.append(assistant_message)

        if not assistant_message.tool_calls:
            return {
                "reply": assistant_message.content or "I could not generate a response.",
                "tool_calls": tool_log
            }

        for tool_call in assistant_message.tool_calls:
            name = tool_call.function.name
            try:
                arguments = json.loads(tool_call.function.arguments or "{}")
                result = run_tool(db, name, arguments)
            except json.JSONDecodeError:
                result = {"error": "The model returned invalid JSON arguments."}

            tool_log.append({
                "tool": name,
                "arguments": arguments if "arguments" in locals() else {},
                "result": result
            })
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

    return {
        "reply": "I reached the maximum number of tool steps. Please simplify the request.",
        "tool_calls": tool_log
    }
