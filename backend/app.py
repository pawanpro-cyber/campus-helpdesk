import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request

from frappe_client import FrappeClient
from validators import CATEGORIES, STATUSES, ApiError, validate_new_ticket, validate_transition


def create_app(frappe_client):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

    def json_body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ApiError("Send a JSON object.")
        return data

    def full_ticket(ticket_id):
        ticket = frappe_client.get_ticket(ticket_id)
        ticket["history"] = frappe_client.get_history(ticket_id)
        return ticket

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify(error=error.message, fields=error.fields), error.status

    @app.get("/api/options")
    def options():
        return jsonify(categories=CATEGORIES, statuses=STATUSES)

    @app.get("/api/tickets")
    def list_tickets():
        status = request.args.get("status", "")
        category = request.args.get("category", "")
        if status and status not in STATUSES:
            raise ApiError("Unknown status filter.")
        if category and category not in CATEGORIES:
            raise ApiError("Unknown category filter.")
        return jsonify(frappe_client.list_tickets(status, category))

    @app.post("/api/tickets")
    def create_ticket():
        ticket = validate_new_ticket(json_body())
        ticket_id = frappe_client.create_ticket(ticket)
        return jsonify(id=ticket_id), 201

    @app.get("/api/tickets/<int:ticket_id>")
    def get_ticket(ticket_id):
        return jsonify(full_ticket(ticket_id))

    @app.post("/api/tickets/<int:ticket_id>/status")
    def change_status(ticket_id):
        data = json_body()
        current = frappe_client.get_ticket(ticket_id)["status"]
        new_status, note = validate_transition(current, data)
        frappe_client.change_status(ticket_id, current, new_status, note)
        return jsonify(id=str(ticket_id), status=new_status)

    return app


def client_from_env():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    missing = [k for k in ("FRAPPE_URL", "FRAPPE_API_KEY", "FRAPPE_API_SECRET") if not os.getenv(k)]
    if missing:
        raise SystemExit("Missing settings in .env: " + ", ".join(missing))
    return FrappeClient(
        os.environ["FRAPPE_URL"],
        os.environ["FRAPPE_API_KEY"],
        os.environ["FRAPPE_API_SECRET"],
        os.getenv("FRAPPE_SITE_HOST"),
    )


if __name__ == "__main__":
    create_app(client_from_env()).run(host="127.0.0.1", port=5001)
