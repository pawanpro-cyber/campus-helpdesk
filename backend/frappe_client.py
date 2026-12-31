"""The only module that talks to Frappe."""

import html
import json
import logging
import re

import requests

from validators import ApiError

log = logging.getLogger(__name__)
LIST_FIELDS = ["name", "subject", "ticket_type", "status", "raised_by", "creation"]


def text_to_html(text):
    # HD Ticket.description is rich text, so escape what the user typed
    return html.escape(text).replace("\r\n", "\n").replace("\n", "<br>")


def html_to_text(value):
    value = re.sub(r"<br\s*/?>|</p>|</div>", "\n", value or "")
    return html.unescape(re.sub(r"<[^>]+>", "", value)).strip()


def to_ticket(row):
    """Return only the fields React needs, with friendly names."""
    return {
        "id": str(row["name"]),
        "title": row.get("subject"),
        "category": row.get("ticket_type"),
        "status": row.get("status"),
        "requester_email": row.get("raised_by"),
        "created_at": row.get("creation"),
    }


class FrappeClient:
    def __init__(self, url, api_key, api_secret, host=None):
        self.url = url.rstrip("/")
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"token {api_key}:{api_secret}"
        self.session.headers["Accept"] = "application/json"
        if host:  # tells a multi-site bench which site to use
            self.session.headers["Host"] = host

    def _call(self, method, path, **kwargs):
        try:
            response = self.session.request(method, self.url + path, timeout=15, **kwargs)
        except requests.RequestException as error:
            log.error("Frappe unreachable: %s", error)
            raise ApiError(
                "Helpdesk did not respond. Refresh to check whether your change was saved.", 502
            )

        if response.status_code == 404:
            raise ApiError("Ticket not found.", 404)
        if response.status_code == 409:
            raise ApiError("The ticket was changed by someone else. Refresh and try again.", 409)
        if not response.ok:
            # Keep Frappe's details in the server log, not in the browser
            log.error("Frappe %s %s: %s", response.status_code, path, response.text[:2000])
            raise ApiError("Helpdesk could not complete the request.", 502)
        return response.json()

    def list_tickets(self, status=None, category=None):
        filters = []
        if status:
            filters.append(["status", "=", status])
        if category:
            filters.append(["ticket_type", "=", category])
        params = {
            "fields": json.dumps(LIST_FIELDS),
            "filters": json.dumps(filters),
            "order_by": "creation desc",
            "limit_page_length": 500,
        }
        rows = self._call("GET", "/api/resource/HD Ticket", params=params)["data"]
        return [to_ticket(row) for row in rows]

    def get_ticket(self, ticket_id):
        if not str(ticket_id).isdigit():                  
            raise ApiError("Ticket not found.", 404)
        row = self._call("GET", f"/api/resource/HD Ticket/{ticket_id}")["data"]
        return {**to_ticket(row), "description": html_to_text(row.get("description"))}

    def get_history(self, ticket_id):
        params = {
            "fields": json.dumps(["from_status", "to_status", "note", "changed_at"]),
            "filters": json.dumps([["ticket", "=", ticket_id]]),
            "order_by": "creation asc",
            "limit_page_length": 100,
        }
        return self._call("GET", "/api/resource/Campus Ticket History", params=params)["data"]

    def create_ticket(self, ticket):
        body = {**ticket, "description": text_to_html(ticket["description"])}
        result = self._call("POST", "/api/method/campus_helpdesk.api.create_ticket", json=body)
        return str(result["message"]["id"])

    def change_status(self, ticket_id, expected_status, new_status, note):
        body = {
            "ticket_id": ticket_id,
            "expected_status": expected_status,
            "new_status": new_status,
            "note": note,
        }
        self._call("POST", "/api/method/campus_helpdesk.api.change_status", json=body)
