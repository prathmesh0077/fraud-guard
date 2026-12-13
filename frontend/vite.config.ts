import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({
  plugins: [tailwindcss()],
  server: {
    allowedHosts: ["fraudguard-web"],
    proxy: { "/api": "http://fraudguard-api:8000" },
  },
});
