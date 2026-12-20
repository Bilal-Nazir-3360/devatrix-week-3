import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=30,
)

# ---------- 1. Lookup function with one validated argument ----------
ORDERS = {"A100": "shipped", "A101": "delivered", "A102": "processing"}


class LookupArgs(BaseModel):
    order_id: str = Field(pattern=r"^A\d{3}$")


def lookup_order(order_id):
    return ORDERS.get(order_id, "order not found")


# ---------- 2. Allowlist: only these tools may run ----------
ALLOWED_TOOLS = {"lookup_order": (lookup_order, LookupArgs)}

# ---------- 3. Tool description shown to the model ----------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Look up the status of an order by its ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Order ID like A100"}
                },
                "required": ["order_id"],
            },
        },
    }
]


# ---------- 4. Our code decides if the call runs ----------
def handle_tool_call(name, args):
    if name not in ALLOWED_TOOLS:
        return "REJECTED: '" + name + "' is not an allowed tool"
    func, schema = ALLOWED_TOOLS[name]
    try:
        valid = schema(**args)
    except ValidationError:
        return "REJECTED: invalid arguments"
    return func(valid.order_id)


# ---------- 5. Ask the model, inspect its request, then run ----------
def ask_model(user_message):
    print("\nUSER:", user_message)
    try:
        reply = client.chat.completions.create(
            model=os.getenv("GEMINI_MODEL"),
            messages=[{"role": "user", "content": user_message}],
            tools=TOOLS,
        )
    except Exception as e:
        print("MODEL ERROR:", type(e).__name__)
        return

    msg = reply.choices[0].message
    if not msg.tool_calls:
        print("NO TOOL REQUESTED. Model said:", msg.content)
        return

    call = msg.tool_calls[0]
    name = call.function.name
    try:
        args = json.loads(call.function.arguments)
    except json.JSONDecodeError:
        print("REJECTED: broken JSON arguments")
        return

    print("MODEL REQUESTED:", name, args)
    print("RESULT:", handle_tool_call(name, args))


if __name__ == "__main__":
    ask_model("Where is my order A100?")
    ask_model("Check order number banana")
    ask_model("Hi, how are you?")

    # Unknown tool name (simulated, the model will not invent one by itself)
    print("\nSIMULATED unknown tool:")
    print("RESULT:", handle_tool_call("delete_all_orders", {}))
