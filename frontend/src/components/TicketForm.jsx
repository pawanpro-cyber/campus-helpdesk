import { useState } from "react";
import { createTicket } from "../api.js";

const EMPTY = { title: "", description: "", category: "", requester_email: "" };

export default function TicketForm({ categories, onCreated }) {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  const update = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    setErrors({});
    setMessage("");
    try {
      const { id } = await createTicket(form);
      setForm(EMPTY);
      setMessage(`Ticket #${id} created.`);
      onCreated(id);
    } catch (error) {
      setErrors(error.fields || {});
      setMessage(error.message);
    } finally {
      setSaving(false);
    }
  }

  const fieldError = (name) => errors[name] && <small className="error">{errors[name]}</small>;

  // noValidate: the Python API is the one that validates
  return (
    <section>
      <h2>Report a problem</h2>
      <form onSubmit={submit} noValidate>
        <label>Title<input name="title" value={form.title} onChange={update} /></label>
        {fieldError("title")}
        <label>Description<textarea name="description" rows="4" value={form.description} onChange={update} /></label>
        {fieldError("description")}
        <label>
          Category
          <select name="category" value={form.category} onChange={update}>
            <option value="">Choose...</option>
            {categories.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        {fieldError("category")}
        <label>Your email<input name="requester_email" type="email" value={form.requester_email} onChange={update} /></label>
        {fieldError("requester_email")}
        <button disabled={saving}>{saving ? "Saving..." : "Create ticket"}</button>
        {message && <p role="status">{message}</p>}
      </form>
    </section>
  );
}
