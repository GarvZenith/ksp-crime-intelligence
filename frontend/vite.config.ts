import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // Relative asset paths — Catalyst site ko "/app/" subpath par serve karta hai,
  // isliye absolute "/assets/..." 404 deta tha. "./" se assets index.html ke
  // relative load hote hain (kahin bhi serve ho, chalega).
  base: "./",
  server: { port: 5173 },
  // Three.js ka sirf EK instance bundle ho — do versions saath aane par
  // 3D graph "determinantAffine is not a function" se crash karta hai.
  resolve: { dedupe: ["three"] },
});
