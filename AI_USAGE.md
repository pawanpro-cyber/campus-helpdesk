# AI usage

Tool: Claude.

## 1. Programming: integrating the Python API with Frappe

Claude guided the integration: `backend/frappe_client.py` calls Frappe's REST API
with a token, and the extension method in `api.py` saves status and history together.
It also helped in fixing two errors found while running it.

## 2. Programming: Frappe integration errors

**Prompt:** I pasted the traceback from `create_api_user`
(`MandatoryError: HD Agent ... agent_name`).

**Accepted:** adding `agent_name` in `setup.py`. Later, opening ticket `0001` returned
"Ticket not found", so ticket IDs were changed from numbers to text
(`backend/app.py`, `backend/frappe_client.py`).

**Verified:** the API key was created; `/api/tickets/0001` returned the ticket;
ticket 0002 went Open -> In Progress -> Resolved; a forced history failure
left ticket 0003 Open with one history entry.

## 3. Other task: setup instructions

**Prompt:** "How to execute it locally?"

**Changed from the upstream files:** Frappe and Helpdesk to `version-16`,
MariaDB 10.8 to 11.8, and the app is appended to `apps.txt` (`docker/`, `README.md`).

**Verified:** checked Python 3.14 and Node 24 in the image; Helpdesk started and
the app connected to it.

## Where my judgment changed the outcome
Claude suggested scripts for the status, categories and API user on setup
I configured them by hand in the Frappe admin instead (`README.md`, section 2).
Verified: created a ticket and moved it to Resolved on that setup.

Claude suggested one small UI fix. I asked to include other UI changes as well,
so status labels, readable dates and cleaner descriptions were added
(`frontend/src`).
