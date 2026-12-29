# AI usage

AI tool used: Claude (Anthropic). Claude wrote the first version of the code and documentation.
Lines marked TODO must be completed with what I actually did.

## 1. Programming: keeping status and history consistent

**Representative prompt:** "Help me code this assignment at graduation level using generic methods."
(followed by the assignment brief)

**What the AI produced:** a small Frappe app whose `change_status` method locks the ticket and writes
status and history in one transaction, instead of two separate REST calls from Python.
Code: `frappe_app/campus_helpdesk/campus_helpdesk/api.py`, `backend/frappe_client.py`.

**What I accepted, changed or rejected:** TODO

**Verification:** TODO (run the failure test in the README and record the ticket number and result).
Before handover, the AI ran the Python tests and a browser flow against a stand-in for Frappe,
not against a real Helpdesk.

## 2. Other task: setup instructions

**Representative prompt:** TODO (the prompt you use to fix or clarify the README while installing)

**What the AI produced:** setup steps in `README.md`, sections 1 and 2.

**What I accepted, changed or rejected:** TODO (which steps failed or needed changing on your machine)

**Verification:** TODO (follow the README from a fresh clone and record the outcome)

## Where my judgment changed the outcome

TODO: one concrete case. Say what the AI suggested, what you decided instead and why.
