"""Load sample tickets through the Python API, so each one has real history."""

import json
from pathlib import Path

import requests

API = "http://127.0.0.1:5001/api"


def call(method, path, **kwargs):
    response = requests.request(method, API + path, timeout=30, **kwargs)
    if not response.ok:
        raise SystemExit(f"{method} {path} failed: {response.status_code} {response.text}")
    return response.json()


def main():
    samples = json.loads(Path(__file__).with_name("tickets.json").read_text())
    existing = {t["title"] for t in call("GET", "/tickets")}
    for sample in samples:
        if sample["title"] in existing:
            print("Skipped (already there):", sample["title"])
            continue
        target = sample.pop("status")
        note = sample.pop("note", "")
        ticket_id = call("POST", "/tickets", json=sample)["id"]
        path = f"/tickets/{ticket_id}/status"
        if target in ("In Progress", "Resolved"):
            call("POST", path, json={"status": "In Progress"})
        if target == "Resolved":
            call("POST", path, json={"status": "Resolved", "note": note})
        print("Created:", ticket_id, sample["title"])


if __name__ == "__main__":
    main()
