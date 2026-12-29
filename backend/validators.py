"""All business rules live here, so they are easy to find and test."""

import re

CATEGORIES = [
    "Learning Portal",
    "Email Account",
    "Software Installation",
    "Student Portal",
    "Other Software",
]
STATUSES = ["Open", "In Progress", "Resolved"]
# current status -> the only status it may move to
NEXT_STATUS = {"Open": "In Progress", "In Progress": "Resolved"}

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
MAX_LENGTHS = {"title": 140, "description": 5000, "category": 140, "requester_email": 140}
MAX_NOTE_LENGTH = 1000


class ApiError(Exception):
    def __init__(self, message, status=400, fields=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.fields = fields or {}


def _text(data, key):
    value = data.get(key)
    return value.strip() if isinstance(value, str) else ""


def validate_new_ticket(data):
    ticket = {key: _text(data, key) for key in MAX_LENGTHS}
    errors = {}
    for key, value in ticket.items():
        if not value:
            errors[key] = "This field is required."
        elif len(value) > MAX_LENGTHS[key]:
            errors[key] = f"Use at most {MAX_LENGTHS[key]} characters."

    if "requester_email" not in errors and not EMAIL_PATTERN.match(ticket["requester_email"]):
        errors["requester_email"] = "Enter a valid email address."
    if "category" not in errors and ticket["category"] not in CATEGORIES:
        errors["category"] = "Choose a category from the list."

    if errors:
        raise ApiError("Please correct the highlighted fields.", 400, errors)
    return ticket


def validate_transition(current, data):
    """Return (new_status, note) or raise ApiError."""
    new_status = _text(data, "status")
    note = _text(data, "note")

    if new_status not in STATUSES:
        raise ApiError("Unknown status.", 400)
    if NEXT_STATUS.get(current) != new_status:
        raise ApiError(f"Invalid transition: {current} -> {new_status}.", 409)
    if new_status == "Resolved" and not note:
        raise ApiError("A resolution note is required.", 400, {"note": "This field is required."})
    if len(note) > MAX_NOTE_LENGTH:
        raise ApiError(f"The note can be at most {MAX_NOTE_LENGTH} characters.", 400)

    # Only the resolving step stores a note
    return new_status, note if new_status == "Resolved" else ""
