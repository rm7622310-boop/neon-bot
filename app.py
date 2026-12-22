from flask import Flask, render_template, request, jsonify
import requests
from datetime import datetime

app = Flask(__name__)

bot_state = {
    "running": False,
    "access_token": "",
    "verify_token": "neon_secret_123",
    "keyword": "help",
    "keyword_reply": "यहाँ हमारी कमांड लिस्ट है: info, price, contact",
    "default_reply": "आपका मैसेज मिल गया है! जल्द ही रिप्लाई किया जाएगा।",
    "logs": []
}

def add_log(message):
    timestamp = datetime.now().strftime("%H:%M:%S")
    bot_state["logs"].insert(0, f"[{timestamp}] {message}")
    if len(bot_state["logs"]) > 50:
        bot_state["logs"].pop()

@app.route("/")
def index():
    return render_template("index.html", state=bot_state)

@app.route("/ping")
def ping():
    return "OK", 200

@app.route("/update", methods=["POST"])
def update_bot():
    data = request.json
    action = data.get("action")

    if action == "start":
        bot_state["access_token"] = data.get("access_token", "").strip()
        bot_state["verify_token"] = data.get("verify_token", "neon_secret_123").strip()
        bot_state["keyword"] = data.get("keyword", "").strip().lower()
        bot_state["keyword_reply"] = data.get("keyword_reply", "").strip()
        bot_state["default_reply"] = data.get("default_reply", "").strip()
        bot_state["running"] = True
        add_log("🚀 BOT STARTED: ऑटो-रिप्लाई चालू हो गया है।")
    elif action == "stop":
        bot_state["running"] = False
        add_log("🛑 BOT STOPPED: ऑटो-रिप्लाई बंद कर दिया गया है।")

    return jsonify({"status": "ok", "running": bot_state["running"], "logs": bot_state["logs"]})

@app.route("/logs")
def get_logs():
    return jsonify({"running": bot_state["running"], "logs": bot_state["logs"]})

@app.route("/webhook", methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == bot_state["verify_token"]:
        add_log("✅ Webhook वेरिफाई हो गया!")
        return challenge, 200
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def handle_messages():
    data = request.get_json()

    if not bot_state["running"]:
        return "BOT_PAUSED", 200

    if data.get("object") == "instagram":
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                if event.get("message") and not event["message"].get("is_echo"):
                    sender_id = event["sender"]["id"]
                    user_text = event["message"].get("text", "").lower()
                    add_log(f"📩 नया DM ({sender_id}): {user_text}")

                    if bot_state["keyword"] and bot_state["keyword"] in user_text:
                        reply = bot_state["keyword_reply"]
                    else:
                        reply = bot_state["default_reply"]

                    send_instagram_dm(sender_id, reply)

    return "EVENT_RECEIVED", 200

def send_instagram_dm(recipient_id, text):
    if not bot_state["access_token"]:
        add_log("⚠️ Error: Access Token खाली है!")
        return

        host = "graph.instagram.com"
    path = "/v21.0/me/messages"
    url = f"https://{host}{path}"
    headers = {
        "Authorization": f"Bearer {bot_state['access_token']}",
        "Content-Type": "application/json"
    }
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text}
    }
    res = requests.post(url, headers=headers, json=payload)
    if res.status_code == 200:
        add_log(f"📤 रिप्लाई भेजा गया ({recipient_id}): {text}")
    else:
        add_log(f"❌ API Error: {res.text}")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
