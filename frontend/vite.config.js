import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The browser calls /api on this server, which forwards to the Python API.
// The browser never talks to Frappe and never sees the API keys.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:5001" } },
});
