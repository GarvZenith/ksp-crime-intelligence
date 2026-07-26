import React from "react";
import ReactDOM from "react-dom/client";
import { HashRouter } from "react-router-dom";

import App from "./App";
import "./index.css";

// HashRouter (BrowserRouter nahi) — Catalyst static hosting site ko "/app/"
// subpath par serve karta hai; hash routing (#/) us subpath par bhi sahi chalta
// hai aur refresh par 404 nahi deta. StrictMode intentionally hataya — 3D
// WebGL canvas double-mount se break ho sakta hai.
ReactDOM.createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <App />
  </HashRouter>,
);
