import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from frappe_client import html_to_text, text_to_html


class FakeFrappe:
    def __init__(self, status="Open"):
        self.status = status
        self.writes = []

    def get_ticket(self, ticket_id):
        return {"id": str(ticket_id), "status": self.status}

    def create_ticket(self, ticket):
        self.writes.append(ticket)
        return "1"

    def change_status(self, *args):
        self.writes.append(args)


def client_for(fake):
    return create_app(fake).test_client()


VALID = {
    "title": "Cannot log in",
    "description": "Error after password reset",
    "category": "Learning Portal",
    "requester_email": "asha@example.edu",
}


def test_creates_valid_ticket():
    fake = FakeFrappe()
    assert client_for(fake).post("/api/tickets", json=VALID).status_code == 201
    assert len(fake.writes) == 1


@pytest.mark.parametrize(
    "field,value",
    [("title", "  "), ("description", ""), ("category", "Cafeteria"), ("requester_email", "asha@")],
)
def test_rejects_bad_ticket(field, value):
    fake = FakeFrappe()
    response = client_for(fake).post("/api/tickets", json={**VALID, field: value})
    assert response.status_code == 400
    assert field in response.get_json()["fields"]
    assert fake.writes == []


@pytest.mark.parametrize("current,new", [("Open", "In Progress"), ("In Progress", "Resolved")])
def test_allows_valid_transition(current, new):
    fake = FakeFrappe(current)
    response = client_for(fake).post("/api/tickets/1/status", json={"status": new, "note": "Fixed"})
    assert response.status_code == 200
    assert fake.writes[0][1:3] == (current, new)


@pytest.mark.parametrize(
    "current,new",
    [("Open", "Resolved"), ("In Progress", "Open"), ("Resolved", "In Progress"), ("Open", "Open")],
)
def test_rejects_invalid_transition(current, new):
    fake = FakeFrappe(current)
    response = client_for(fake).post("/api/tickets/1/status", json={"status": new, "note": "x"})
    assert response.status_code == 409
    assert fake.writes == []


@pytest.mark.parametrize("note", ["", "   \n ", None, 5])
def test_rejects_blank_resolution_note(note):
    fake = FakeFrappe("In Progress")
    response = client_for(fake).post("/api/tickets/1/status", json={"status": "Resolved", "note": note})
    assert response.status_code == 400
    assert fake.writes == []


def test_description_is_escaped_and_restored():
    text = "<script>alert(1)</script>\nsecond line"
    assert "<script>" not in text_to_html(text)
    assert html_to_text(text_to_html(text)) == text
