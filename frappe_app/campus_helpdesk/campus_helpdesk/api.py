"""Write operations that must change a ticket and its history together.

Frappe runs each POST request in one database transaction. It commits when the
method returns and rolls back when the method raises. So the ticket and its
history row are always saved together or not at all. Do not call
frappe.db.commit() here.
"""

import frappe


class StatusConflict(frappe.ValidationError):
    http_status_code = 409


@frappe.whitelist(methods=["POST"])
def create_ticket(title, description, category, requester_email):
    frappe.has_permission("HD Ticket", "create", throw=True)
    ticket = frappe.get_doc(
        {
            "doctype": "HD Ticket",
            "subject": title,
            "description": description,
            "ticket_type": category,
            "raised_by": requester_email,
            "status": "Open",
        }
    ).insert()
    _add_history(ticket.name, "", "Open", "")
    return {"id": ticket.name}


@frappe.whitelist(methods=["POST"])
def change_status(ticket_id, expected_status, new_status, note=""):
    # for_update locks the row, so two agents cannot both move the same ticket
    ticket = frappe.get_doc("HD Ticket", ticket_id, for_update=True)
    ticket.check_permission("write")

    if ticket.status != expected_status:
        frappe.throw(
            "The ticket was changed by someone else. Refresh and try again.",
            StatusConflict,
        )

    ticket.status = new_status
    if new_status == "Resolved" and ticket.meta.has_field("resolution_details"):
        ticket.resolution_details = frappe.utils.escape_html(note)
    ticket.save()

    _add_history(ticket.name, expected_status, new_status, note)
    return {"id": ticket.name}


def _add_history(ticket_id, from_status, to_status, note):
    # Demo switch to prove rollback. See "Failure test" in the README.
    if frappe.conf.get("campus_simulate_history_failure"):
        frappe.throw("Simulated history write failure")

    frappe.get_doc(
        {
            "doctype": "Campus Ticket History",
            "ticket": ticket_id,
            "from_status": from_status,
            "to_status": to_status,
            "note": note,
            "changed_at": frappe.utils.now_datetime(),
        }
    ).insert(ignore_permissions=True)
