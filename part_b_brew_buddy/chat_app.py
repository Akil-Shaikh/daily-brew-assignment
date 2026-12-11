"""Flask web server for the Daily Brew 'Brew Buddy' interactive chatbot."""

import os

from flask import Flask, jsonify, render_template, request

from chat_service import CHAT_CACHE_PATH, handle_chat_message
from optimized import OptimizedBrewBuddy

MAX_MESSAGE_LENGTH = 1000


def create_app(buddy: OptimizedBrewBuddy | None = None) -> Flask:
    """Create and configure the Brew Buddy Flask application."""
    app = Flask(__name__)
    shared_buddy = buddy or OptimizedBrewBuddy(use_cache=True, cache_path=CHAT_CACHE_PATH)

    @app.route("/")
    def index():
        return render_template("chat.html")

    @app.route("/api/chat", methods=["POST"])
    def api_chat():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Invalid JSON request body."}), 400

        message = str(payload.get("message", "")).strip()
        if not message:
            return jsonify({"error": "Please enter a message before sending."}), 400
        if len(message) > MAX_MESSAGE_LENGTH:
            return jsonify({"error": f"Message must be under {MAX_MESSAGE_LENGTH} characters."}), 400

        history = payload.get("history")
        try:
            result = handle_chat_message(message, history=history, buddy=shared_buddy)
            return jsonify(result), 200
        except Exception:
            return jsonify({
                "error": "Brew Buddy is temporarily unavailable. Please try again in a moment."
            }), 500

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="127.0.0.1", port=port, debug=False)
