

from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv
import os
import sqlite3
import json
import urllib.request
import urllib.parse
from datetime import datetime

load_dotenv()

app = Flask(__name__)

DATABASE = "database/drishti.db"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OLOSTEP_API_KEY = os.getenv("OLOSTEP_API_KEY")

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

CRAWL_ID = "crawl_4433xoz3h8"
RESTAURANT_CONTEXT = None
RESTAURANT_NAME = "Saanjh Kitchen & Company"

MENU = {
    "idli": 40,
    "dosa": 60,
    "masala dosa": 80,
    "veg biryani": 120,
    "paneer biryani": 160,
    "meals": 100,
    "coffee": 30,
    "tea": 20
}

ITEM_ALIASES = {
    "idlis": "idli",
    "dosas": "dosa",
    "masala dosas": "masala dosa",
    "veg biryanis": "veg biryani",
    "paneer biryanis": "paneer biryani"
}

LANGUAGES = {
    "en-IN": "English",
    "te-IN": "Telugu",
    "hi-IN": "Hindi"
}


def init_db():
    os.makedirs("database", exist_ok=True)

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            items TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT DEFAULT 'Confirmed',
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


init_db()


def calculate_order(items_text):
    total = 0
    order_details = []

    entries = items_text.split(",")

    for entry in entries:
        entry = entry.strip().lower()
        parts = entry.split(maxsplit=1)

        if len(parts) != 2:
            raise ValueError(
                "Use the format: 2 masala dosa, 1 idli"
            )

        try:
            quantity = int(parts[0])
        except ValueError:
            raise ValueError("Please enter a valid quantity.")

        if quantity <= 0 or quantity > 50:
            raise ValueError("Quantity must be between 1 and 50.")

        item_name = parts[1].strip()
        item_name = ITEM_ALIASES.get(item_name, item_name)

        if item_name not in MENU:
            raise ValueError(
                f"{item_name.title()} is not available in our menu."
            )

        item_total = quantity * MENU[item_name]
        total += item_total

        order_details.append(
            f"{quantity} x {item_name.title()} (₹{item_total})"
        )

    if not order_details:
        raise ValueError("Please enter at least one item.")

    return order_details, total


def olostep_request(url):
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {OLOSTEP_API_KEY}",
            "Accept": "application/json"
        }
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def get_restaurant_context():
    global RESTAURANT_CONTEXT

    if RESTAURANT_CONTEXT is not None:
        return RESTAURANT_CONTEXT

    if not OLOSTEP_API_KEY:
        return ""

    try:
        pages_url = (
            f"https://api.olostep.com/v1/crawls/"
            f"{CRAWL_ID}/pages"
        )

        pages_data = olostep_request(pages_url)
        pages = pages_data.get("pages", [])

        collected_content = []

        for page in pages[:5]:
            retrieve_id = page.get("retrieve_id")

            if not retrieve_id:
                continue

            params = urllib.parse.urlencode({
                "retrieve_id": retrieve_id,
                "formats": "markdown"
            })

            retrieve_url = (
                "https://api.olostep.com/v1/retrieve?"
                + params
            )

            page_data = olostep_request(retrieve_url)
            markdown = page_data.get("markdown_content", "")

            if markdown:
                collected_content.append(
                    f"Website page: {page.get('url', '')}\n"
                    f"{markdown[:6000]}"
                )

        RESTAURANT_CONTEXT = "\n\n".join(collected_content)
        return RESTAURANT_CONTEXT

    except Exception as e:
        print("Olostep API Error:", str(e))
        return ""


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}

    message = data.get("message", "").strip()
    language_code = data.get("language", "en-IN")
    language_name = LANGUAGES.get(language_code, "English")

    if not message:
        return jsonify({"reply": "Please tell me how I can help."})

    if not client:
        return jsonify({"reply": "AI setup is incomplete. Please check the API key."})

    restaurant_context = get_restaurant_context()

    order_state = data.get("order_state")

    if not isinstance(order_state, dict):
        order_state = None

    system_prompt = f"""
You are DRISHTI, a friendly multilingual AI receptionist
for {RESTAURANT_NAME}.

The customer's selected language is {language_name}.
Reply in the language used in the latest customer message.
Keep replies short and natural for voice conversations.

Your responsibilities:
- Answer restaurant questions.
- Explain menu items and prices.
- Help customers place orders.
- Collect customer name and phone number.
- Ask for final order confirmation.
- Never claim an order is saved unless the server confirms it.

MENU:
{MENU}

WEBSITE INFORMATION:
{restaurant_context if restaurant_context else "No website information available."}

IMPORTANT:
You must return a valid JSON object only.
Do not use Markdown or code fences.

Use exactly these fields:
- reply: A short natural response to the customer.
- is_order_request: true or false.
- items: Order items in this format: "2 masala dosa, 1 coffee".
  Use an empty string if no items were mentioned.
- customer_name: Customer's name, or empty string.
- phone: Customer's phone number, or empty string.
- confirmation: true if the customer clearly confirms,
  false if the customer clearly rejects, otherwise null.
- cancel: true if the customer wants to cancel the order,
  otherwise false.

Extract only information actually provided by the customer.
Do not invent names, phone numbers, quantities or menu items.
If the customer asks a general restaurant question, answer normally.
"""

    try:
        conversation_history = data.get("history", [])

        messages = [
            {"role": "system", "content": system_prompt}
        ]

        if isinstance(conversation_history, list):
            for item in conversation_history[-12:]:
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = item.get("content", "")

                if role in ["user", "assistant"] and isinstance(content, str):
                    messages.append({
                        "role": role,
                        "content": content[:3000]
                    })

        messages.append({
            "role": "user",
            "content": f"""
Current customer message: {message}

Current order information:
{json.dumps(order_state) if order_state else "No order started."}

Extract the information from the latest customer message.
Return the required JSON object.
"""
        })

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=0.1,
            max_completion_tokens=500,
            response_format={"type": "json_object"}
        )

        result = json.loads(response.choices[0].message.content)
        print("AI ORDER DATA:", result)

        reply = result.get("reply", "How can I help you?")
        items_text = result.get("items", "").strip()
        customer_name = result.get("customer_name", "").strip()
        phone = result.get("phone", "").strip()
        confirmation = result.get("confirmation")
        cancel = result.get("cancel", False)

        # Start a new order
        if order_state is None and result.get("is_order_request") and items_text:
            try:
                order_details, total = calculate_order(items_text)

                order_state = {
                    "stage": "customer_name",
                    "customer_name": "",
                    "phone": "",
                    "items": items_text,
                    "formatted_items": ", ".join(order_details),
                    "total": total
                }

                reply = "Your total is ₹" + str(total) + ". May I have your name?"

            except ValueError as e:
                reply = str(e)

        # Collect customer name
        elif order_state and order_state.get("stage") == "customer_name":
            if customer_name:
                order_state["customer_name"] = customer_name
                order_state["stage"] = "phone"
                reply = "Thank you, " + customer_name + ". May I have your phone number?"
            else:
                reply = "May I have your name, please?"

        # Collect phone number
        elif order_state and order_state.get("stage") == "phone":
            digits = "".join(filter(str.isdigit, phone))

            if 7 <= len(digits) <= 15:
                order_state["phone"] = digits
                order_state["stage"] = "confirmation"

                reply = (
                    "Please confirm your order. "
                    + order_state["formatted_items"]
                    + ". Your total is ₹"
                    + str(order_state["total"])
                    + ". Should I place this order?"
                )
            else:
                reply = "Please provide a valid phone number."

        # Final confirmation
        elif order_state and order_state.get("stage") == "confirmation":

            if cancel or confirmation is False:
                order_state = None
                reply = "Your order has been cancelled. Let me know if you need anything else."

            elif confirmation is True:
                conn = sqlite3.connect(DATABASE)
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO orders
                    (customer_name, phone, items, total, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    order_state["customer_name"],
                    order_state["phone"],
                    order_state["formatted_items"],
                    order_state["total"],
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))

                order_id = cursor.lastrowid
                conn.commit()
                conn.close()

                reply = (
                    "Your order has been placed successfully! "
                    "Your order ID is " + str(order_id) + ". Thank you!"
                )

                order_state = None

            else:
                reply = "Please say yes to place the order or no to cancel it."

        return jsonify({
            "reply": reply,
            "order_state": order_state
        })

    except Exception as e:
        print("Groq API Error:", str(e))

        return jsonify({
            "reply": "Sorry, I'm having trouble connecting to my AI service. Please try again.",
            "order_state": order_state
        })
@app.route("/calculate-total", methods=["POST"])
def calculate_total():
    data = request.get_json() or {}
    items_text = data.get("items", "").strip()

    if not items_text:
        return jsonify({
            "success": False,
            "message": "Please enter your order items."
        }), 400

    try:
        order_details, total = calculate_order(items_text)

        return jsonify({
            "success": True,
            "items": ", ".join(order_details),
            "total": total
        })

    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 400


@app.route("/place-order", methods=["POST"])
def place_order():
    data = request.get_json() or {}

    customer_name = data.get("customer_name", "").strip()
    phone = data.get("phone", "").strip()
    items_text = data.get("items", "").strip()

    if not customer_name or not phone or not items_text:
        return jsonify({
            "success": False,
            "message": "Please fill in all order details."
        }), 400

    try:
        order_details, total = calculate_order(items_text)

    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 400

    formatted_items = ", ".join(order_details)

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO orders
        (customer_name, phone, items, total, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        customer_name,
        phone,
        formatted_items,
        total,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    order_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Order confirmed successfully!",
        "order_id": order_id,
        "items": formatted_items,
        "total": total
    })


@app.route("/orders", methods=["GET"])
def get_orders():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders ORDER BY id DESC")

    orders = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return jsonify(orders)
@app.route("/order-history")
def order_history():
    return render_template("order_history.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)
