"""One-off setup, run with `bench execute`. Safe to run more than once."""

import frappe

CATEGORIES = [
    "Learning Portal",
    "Email Account",
    "Software Installation",
    "Student Portal",
    "Other Software",
]
API_USER = "campus.api@example.edu"


def run():
    """Create the In Progress status and the ticket types used as categories."""
    if not frappe.db.exists("HD Ticket Status", "In Progress"):
        frappe.get_doc(
            {
                "doctype": "HD Ticket Status",
                "label_agent": "In Progress",
                # "Open" keeps the SLA clock running while someone works on it.
                "category": "Open",
                "color": "Orange",
                "enabled": 1,
            }
        ).insert()

    for name in CATEGORIES:
        if not frappe.db.exists("HD Ticket Type", name):
            # "name" is set directly because naming rules differ between versions
            doc = frappe.new_doc("HD Ticket Type")
            doc.name = name
            if doc.meta.has_field("ticket_type"):
                doc.ticket_type = name
            doc.insert(set_name=name)

    frappe.db.commit()
    print("Status and ticket types are ready.")


def create_api_user():
    """Create the private user for the Python API and print new keys once."""
    if frappe.db.exists("User", API_USER):
        user = frappe.get_doc("User", API_USER)
    else:
        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": API_USER,
                "first_name": "Campus API",
                "send_welcome_email": 0,
            }
        ).insert()
    user.add_roles("Agent")

    if not frappe.db.exists("HD Agent", {"user": API_USER}):
        frappe.get_doc({"doctype": "HD Agent", "user": API_USER, "agent_name": "Campus API"}).insert()

    user.reload()
    api_secret = frappe.generate_hash(length=32)
    user.api_key = user.api_key or frappe.generate_hash(length=15)
    user.api_secret = api_secret
    user.save()
    frappe.db.commit()

    print(f"FRAPPE_API_KEY={user.api_key}")
    print(f"FRAPPE_API_SECRET={api_secret}")
