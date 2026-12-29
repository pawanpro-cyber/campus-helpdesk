# Campus Software Helpdesk

Students and staff report software problems. Support moves them Open -> In Progress -> Resolved.

    React (localhost:5173) -> Python/Flask API (:5001) -> Frappe Helpdesk (:8000)

## Versions

Fill in the right-hand column from your own machine (`bench version` and
`sh scripts/record_versions.sh`, run inside `frappe-bench`).

| Component | Target | Actually used (tag + commit) |
|---|---|---|
| Frappe | branch `version-16` | TODO |
| Helpdesk | branch `version-16` (16.4.0) | TODO |
| Telephony | upstream default | TODO |
| Python API | Flask 3.1.3, requests 2.34.2 | TODO: Python version |
| UI | React 19, Vite 6 | TODO: Node version |

For a repeatable setup, use the recorded tags instead of the branch names and commit `frontend/package-lock.json`.

## 1. Start Frappe Helpdesk

Needs Docker with Compose, and git.

1. In a new folder outside this repository, download `docker/docker-compose.yml` and
   `docker/init.sh` from the `develop` branch of https://github.com/frappe/helpdesk.
2. Edit `init.sh`: set the Frappe branch in `bench init` to `version-16`, and add or change
   `--branch version-16` on `bench get-app helpdesk`. Frappe 16 needs Python 3.14 and Node 24.
3. `docker compose up -d`, then `docker compose logs -f frappe` until bench has started.
4. Open http://helpdesk.localhost:8000/helpdesk (local demo login `Administrator` / `admin`).

## 2. Install the extension and configure

From the folder holding `docker-compose.yml` (replace `/path/to/repo`):

    docker compose cp /path/to/repo/frappe_app/campus_helpdesk frappe:/home/frappe/frappe-bench/apps/
    docker compose exec -u root frappe chown -R frappe:frappe /home/frappe/frappe-bench/apps/campus_helpdesk
    docker compose exec frappe bash

Inside the container:

    cd /home/frappe/frappe-bench
    ./env/bin/pip install -e apps/campus_helpdesk
    ls -1 apps > sites/apps.txt
    bench --site helpdesk.localhost install-app campus_helpdesk
    bench --site helpdesk.localhost set-config -p mute_emails 1
    bench --site helpdesk.localhost execute campus_helpdesk.setup.run
    bench --site helpdesk.localhost execute campus_helpdesk.setup.create_api_user
    exit

Then `docker compose restart frappe`.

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

- [ ] Submit an empty form: each field shows an error.
- [ ] Enter the email `abc@`: it is rejected.
- [ ] Create a valid ticket: it appears first in the list with status Open.
- [ ] Filter by status Open and by its category: it is still listed. Pick another category: it is not.
- [ ] On the Open ticket choose **Resolved** and update: "Invalid transition".
- [ ] Choose In Progress and update.
- [ ] Choose Resolved, leave the note as spaces, update: "A resolution note is required".
- [ ] Enter a note and update: status is Resolved.
- [ ] History shows three entries with times, and the note on the last one.
- [ ] Restart the Python API and reload the page: the history is still there.
- [ ] In Helpdesk, open the same HD Ticket and the Campus Ticket History list: they match.
- [ ] Browser developer tools, Network tab: requests go only to `localhost:5173/api/...`.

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
