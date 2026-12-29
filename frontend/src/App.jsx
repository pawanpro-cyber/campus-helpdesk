import { useCallback, useEffect, useState } from "react";
import { getOptions, listTickets } from "./api.js";
import TicketForm from "./components/TicketForm.jsx";
import TicketList from "./components/TicketList.jsx";
import TicketDetail from "./components/TicketDetail.jsx";

export default function App() {
  const [options, setOptions] = useState({ categories: [], statuses: [] });
  const [filters, setFilters] = useState({ status: "", category: "" });
  const [tickets, setTickets] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0); // bump to reload the list

  useEffect(() => {
    getOptions().then(setOptions).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    let stale = false; // ignore replies for filters that are no longer selected
    listTickets(filters)
      .then((rows) => {
        if (!stale) {
          setTickets(rows);
          setError("");
        }
      })
      .catch((e) => !stale && setError(e.message));
    return () => {
      stale = true;
    };
  }, [filters, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);

  return (
    <main>
      <h1>Campus Software Helpdesk</h1>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="columns">
        <div>
          <TicketForm
            categories={options.categories}
            onCreated={(id) => {
              setSelectedId(id);
              reload();
            }}
          />
          <TicketList
            tickets={tickets}
            options={options}
            filters={filters}
            onFilter={setFilters}
            selectedId={selectedId}
            onSelect={setSelectedId}
          />
        </div>
        {selectedId ? (
          <TicketDetail key={selectedId} id={selectedId} statuses={options.statuses} onChanged={reload} />
        ) : (
          <section><p>Select a ticket to see its details and history.</p></section>
        )}
      </div>
    </main>
  );
}
