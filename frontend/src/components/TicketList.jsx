export default function TicketList({ tickets, options, filters, onFilter, selectedId, onSelect }) {
  const update = (e) => onFilter({ ...filters, [e.target.name]: e.target.value });

  return (
    <section>
      <h2>Tickets</h2>
      <div className="filters">
        <label>
          Status
          <select name="status" value={filters.status} onChange={update}>
            <option value="">All</option>
            {options.statuses.map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        <label>
          Category
          <select name="category" value={filters.category} onChange={update}>
            <option value="">All</option>
            {options.categories.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
      </div>
      {tickets.length === 0 && <p>No tickets found.</p>}
      <ul className="tickets">
        {tickets.map((t) => (
          <li key={t.id}>
            <button className={t.id === selectedId ? "selected" : ""} onClick={() => onSelect(t.id)}>
              <strong>#{t.id} {t.title}</strong>
              <span>{t.status} · {t.category || "No category"} · {t.created_at?.slice(0, 16)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
