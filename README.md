# Campus Software Helpdesk

Students and staff report software problems. Support moves them Open -> In Progress -> Resolved.

    React (localhost:5173) -> Python/Flask API (:5001) -> Frappe Helpdesk (:8000)

## Versions

Versions this was run with (Windows host, 31 December 2026):

| Component | Version | Commit |
|---|---|---|
| Frappe | v16.69.0 | 80f0e49c02dae61fb1f7c7c86b5794c85150f2ab |
| Helpdesk | v16.4.0 | 251c77ee432d943c5bba371a517c7b3c858e8346 |
| Telephony | untagged | ce3eed5283b4145c4d9fd9e79f3fc24aff0a5896 |

- Containers: `frappe/bench@sha256:e547017b6578b783c9ed040f3b57e5858e68ebf0270d72bec4f1e4d457a293bc`
  (Python 3.14.11, Node 24.24.0), MariaDB 11.8, redis:alpine
- Host: Docker 29.10.2, Compose v5.8.1, Python 3.14.11, Node 26.15.1, npm 11.21.3
- Python packages: see `backend/requirements.txt`. UI packages: see `frontend/package-lock.json`.

`docker/init.sh` follows the `version-16` branches, so a later install may get newer commits.

## 1. Start Frappe Helpdesk

Needs Docker Desktop (Compose v2) and Git. The files in `docker/` are the upstream Helpdesk
development files, changed to Frappe and Helpdesk `version-16` and MariaDB 11.8.

    cd docker
    docker compose up -d
    docker compose logs -f frappe     # first start takes a long time; Ctrl+C closes the log only

Then open http://helpdesk.localhost:8000/helpdesk (local demo login `Administrator` / `admin`).

Use `docker compose stop` and `docker compose start` to pause and resume. Do not use
`docker compose down`: the bench lives inside the container and would be rebuilt, losing tickets.

## 2. Install the extension and configure

From the `docker` folder:

    docker compose cp ../frappe_app/campus_helpdesk frappe:/home/frappe/frappe-bench/apps/
    docker compose exec -u root frappe chown -R frappe:frappe /home/frappe/frappe-bench/apps/campus_helpdesk
    docker compose exec frappe bash

Inside the container:

    cd /home/frappe/frappe-bench
    ./env/bin/pip install -e apps/campus_helpdesk
    printf '\ncampus_helpdesk\n' >> sites/apps.txt
    bench --site helpdesk.localhost install-app campus_helpdesk
    exit

Then `docker compose restart frappe`.

Configure the status, categories and API user

Log in to http://helpdesk.localhost:8000/app as Administrator.

- HD Ticket Status (/app/hd-ticket-status) -> Add: label In Progress, category Open, enabled. Category Open keeps the SLA clock running.
- HD Ticket Type (/app/hd-ticket-type) -> Add each of these, spelled exactly: Learning Portal, Email Account, Software Installation, Student Portal, Other Software. These are the categories (the ticket's ticket_type).
- User (/app/user) -> Add: email campus.api@example.edu, first name Campus API, untick Send Welcome Email, save. Then tick the role Agent and save.
- HD Agent (/app/hd-agent) -> Add: user campus.api@example.edu, agent name Campus API, save. Skip this if the     agent record already exists.
- Open the user again, find API Access (it may be under Settings) and click Generate Keys. Copy the API Secret at once and the API Key, for section 3.

Shortcuts (run inside the container) instead of the steps above:

bench --site helpdesk.localhost execute campus_helpdesk.setup.run              # steps 1-2
bench --site helpdesk.localhost execute campus_helpdesk.setup.create_api_user  # steps 3-5

What this configures:

- **In Progress**: an `HD Ticket Status` with category `Open`, so the SLA clock keeps running.
  To do it by hand: Desk -> HD Ticket Status -> New.
- **Categories**: stored as `HD Ticket Type` records (the ticket's `ticket_type`).
- **History**: the `Campus Ticket History` DocType. Agents can read it; only the extension writes it.
- **API user**: `campus.api@example.edu` with the Agent role.

## 3. Private access

    cp .env.example .env

Paste the key and secret printed by `create_api_user`. `.env` is git-ignored. Only the Python API
reads it; the browser never receives the keys. Running `create_api_user` again replaces the secret.

## 4. Run

    # terminal 1
    python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r backend/requirements.txt
    python backend/app.py

    # terminal 2
    cd frontend && npm install && npm run dev          # http://localhost:5173

    # terminal 3, once: load sample tickets (with the virtual environment active)
    python seed/seed.py

API tests (no Frappe needed): `python -m pytest backend/tests`

## API

| Method and path | Purpose |
|---|---|
| GET /api/options | categories and statuses |
| GET /api/tickets?status=&category= | newest first (up to 500) |
| POST /api/tickets | `title, description, category, requester_email` |
| GET /api/tickets/<id> | details and history |
| POST /api/tickets/<id>/status | `status, note` |

## Manual verification checklist

- Submit an empty form: each field shows an error.
- Enter the email `abc@`: it is rejected.
- Create a valid ticket: it appears first in the list with status Open.
- Filter by status Open and by its category: it is still listed. Pick another category: it is not.
- On the Open ticket choose **Resolved** and update: "Invalid transition".
- Choose In Progress and update.
- Choose Resolved, leave the note as spaces, update: "A resolution note is required".
- Enter a note and update: status is Resolved.
- History shows three entries with times, and the note on the last one.
- Restart the Python API and reload the page: the history is still there.
- In Helpdesk, open the same HD Ticket and the Campus Ticket History list: they match.

### Failure test (status and history stay together)

In the container:

    bench --site helpdesk.localhost set-config -p campus_simulate_history_failure 1

Restart Frappe, then move an Open ticket to In Progress. Expected: an error, the ticket is still
Open in both the UI and Helpdesk, and no new history row. Then switch it off and restart again:

    bench --site helpdesk.localhost set-config -p campus_simulate_history_failure 0

## How status and history stay consistent

A status change is one POST to `campus_helpdesk.api.change_status`. Frappe runs it in one database
transaction: it locks the ticket row, checks the status is still the one Python validated, saves the
ticket and inserts the history row. If any step raises, both writes are rolled back. Calling the
built-in REST API twice (update ticket, then insert history) could not guarantee this.
Creating a ticket and its first history row works the same way.

### Path of a status update

1. `frontend/src/components/TicketDetail.jsx` calls `changeStatus` in `src/api.js`.
2. `POST /api/tickets/<id>/status` in `backend/app.py` reads the current status.
3. `validate_transition` in `backend/validators.py` checks the move and the note.
4. `backend/frappe_client.py` calls the Frappe method with the expected status.
5. `frappe_app/.../api.py` saves status and history together.

## Limitations

- No login (out of scope), so keep this on your own machine.
- Changes made directly in the Helpdesk UI or REST API skip these rules and are not in the history.
- If a create request times out, check the list before retrying, or a duplicate may be made.

## Troubleshooting

- API shows "Helpdesk could not complete the request": read the Flask terminal; it logs Frappe's reply.
- 401/403 there: check the key and secret in `.env`.
- Site not found: `FRAPPE_SITE_HOST` must equal the site name.
