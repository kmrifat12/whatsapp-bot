import os
import requests
from flask import Flask, request

app = Flask(__name__)

VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "")
WA_TOKEN = os.environ.get("WA_TOKEN", "")
PHONE_ID = os.environ.get("PHONE_ID", "")
GEMINI_KEY = os.environ.get("GEMINI_KEY", "")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash:generateContent"
)

SYSTEM_PROMPT = (
    "You are a helpful personal assistant on WhatsApp. "
    "Reply in the same language the user writes in. "
    "Keep answers short and clear."
)


def ask_gemini(text):
    body = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": text}]}],
    }
    r = requests.post(
        GEMINI_URL, params={"key": GEMINI_KEY}, json=body, timeout=30
    )
    r.raise_for_status()
    data = r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def send_whatsapp(to, text):
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {WA_TOKEN}"}
    body = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text[:4000]},
    }
    requests.post(url, headers=headers, json=body, timeout=30)


@app.route("/", methods=["GET"])
def home():
    return "Bot is running"


@app.route("/webhook", methods=["GET"])
def verify():
    if (
        request.args.get("hub.mode") == "subscribe"
        and request.args.get("hub.verify_token") == VERIFY_TOKEN
    ):
        return request.args.get("hub.challenge", ""), 200
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def incoming():
    data = request.get_json(silent=True) or {}
    try:
        value = data["entry"][0]["changes"][0]["value"]
        messages = value.get("messages")
        if messages:
            msg = messages[0]
            if msg.get("type") == "text":
                sender = msg["from"]
                reply = ask_gemini(msg["text"]["body"])
                send_whatsapp(sender, reply)
    except Exception as e:
        print("Error:", e)
    return "OK", 200
