import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Khi dev: gọi /api/... sẽ được proxy sang FastAPI ở cổng 8000
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});
