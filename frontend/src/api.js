// Every request goes to the Python API through the relative /api path.
async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "Something went wrong.");
    error.fields = data.fields || {};
    throw error;
  }
  return data;
}

const post = (path, body) => request(path, { method: "POST", body: JSON.stringify(body) });

export const getOptions = () => request("/options");
export const listTickets = (filters) => request(`/tickets?${new URLSearchParams(filters)}`);
export const getTicket = (id) => request(`/tickets/${id}`);
export const createTicket = (ticket) => post("/tickets", ticket);
export const changeStatus = (id, status, note) => post(`/tickets/${id}/status`, { status, note });
