import { useCallback, useEffect, useState } from "react";
import { changeStatus, getTicket } from "../api.js";

export default function TicketDetail({ id, statuses, onChanged }) {
  const [ticket, setTicket] = useState(null);
  const [status, setStatus] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(
    () =>
      getTicket(id).then((t) => {
        setTicket(t);
        setStatus(t.status === "Open" ? "In Progress" : "Resolved");
      }),
    [id]
  );

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [load]);

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await changeStatus(id, status, note);
      setNote("");
      await load();
      onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (!ticket) return <section><p className="error">{error || "Loading..."}</p></section>;

  return (
    <section>
      <h2>#{ticket.id} {ticket.title}</h2>
      <p>{ticket.status} · {ticket.category} · {ticket.requester_email}</p>
      <p className="description">{ticket.description}</p>

      {/* All statuses are offered on purpose, to show that the API rejects invalid moves */}
      <form onSubmit={submit}>
        <label>
          Move to
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            {statuses.map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        {status === "Resolved" && (
          <label>Resolution note<textarea rows="3" value={note} onChange={(e) => setNote(e.target.value)} /></label>
        )}
        <button disabled={saving}>{saving ? "Saving..." : "Update status"}</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}

      <h3>History</h3>
      {ticket.history.length === 0 && <p>No changes made through this application.</p>}
      <ol>
        {ticket.history.map((h) => (
          <li key={h.changed_at + h.to_status}>
            <strong>{h.from_status ? `${h.from_status} → ${h.to_status}` : `Created as ${h.to_status}`}</strong>
            {" "}at {h.changed_at.slice(0, 19)}
            {h.note && <p className="description">Note: {h.note}</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}
