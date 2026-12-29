import os
import requests
from flask import Flask, request
from openai import OpenAI

app = Flask(__name__)

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN")
INSTAGRAM_TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN")
INSTAGRAM_USER_ID = os.environ.get("INSTAGRAM_USER_ID")
API_VERSION = os.environ.get("GRAPH_API_VERSION", "v27.0")


@app.route("/", methods=["GET"])
def home():
    return "Bilal AI Assistant is running!"


@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200

    return "Verification failed", 403


def ask_chatgpt(message):
    response = client.responses.create(
        model=os.environ.get("OPENAI_MODEL", "gpt-6.3-astra"),
        instructions="أنت مساعد ذكي وودود، أجب باللغة العربية وبأسلوب بسيط.",
        input=message
    )
    return response.output_text


def send_instagram_message(user_id, text):
    url = (
        f"https://graph.instagram.com/{API_VERSION}/"
        f"{INSTAGRAM_USER_ID}/messages"
    )

    requests.post(
        url,
        headers={"Authorization": f"Bearer {INSTAGRAM_TOKEN}"},
        json={
            "recipient": {"id": user_id},
            "message": {"text": text}
        },
        timeout=20
    ).raise_for_status()


@app.route("/webhook", methods=["POST"])
def receive_message():
    data = request.get_json(silent=True) or {}

    for entry in data.get("entry", []):
        for event in entry.get("messaging", []):
            message = event.get("message", {})
            sender = event.get("sender", {}).get("id")
            text = message.get("text")

            if sender and text and not message.get("is_echo"):
                answer = ask_chatgpt(text)
                send_instagram_message(sender, answer)

    return "OK", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
