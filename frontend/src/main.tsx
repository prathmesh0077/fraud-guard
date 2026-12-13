import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter,
  NavLink,
  Link,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import "material-symbols/outlined.css";
import "./styles/main.css";
import { client } from "./api";
import { Overview } from "./overview";
import { I } from "./ui";
import { Simulator, History, Detail, Upload } from "./workflows";
import { Model } from "./model";
const links = [
  ["/", "Overview", "dashboard"],
  ["/simulator", "Simulator", "science"],
  ["/transactions", "Transactions", "receipt_long"],
  ["/batch", "Batch analysis", "upload_file"],
  ["/model", "Model performance", "monitoring"],
];
const staticMode = import.meta.env.MODE === "report";
const disclaimer =
  "FraudGuard uses simulated financial data for educational purposes. Predictions are experimental and must not be used to make real financial decisions.";
function App() {
  const { pathname: path } = useLocation();
  const [guest, setGuest] = useState(false);
  const [dark, theme] = useState(
    localStorage.theme
      ? localStorage.theme === "dark"
      : matchMedia("(prefers-color-scheme: dark)").matches,
  );
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [path]);
  const title =
    links.find((l) => l[0] === "/" + path.split("/")[1])?.[1] ||
    "About FraudGuard";
  const logo = (
    <span className="logo">
      <I n="verified_user" />
      FraudGuard
    </span>
  );
  const toggle = (
    <button
      className="toggle"
      aria-label="Toggle theme"
      onClick={() => theme(!dark)}
    >
      <I n={dark ? "light_mode" : "dark_mode"} />
    </button>
  );
  if (staticMode)
    return (
      <main className="report">
        <header>
          {logo}
          {toggle}
        </header>
        <h1>Model performance</h1>
        <p>
          {disclaimer} Derived from{" "}
          <a href="https://www.kaggle.com/datasets/ealaxi/paysim1">
            PaySim v2 by Edgar Lopez-Rojas
          </a>{" "}
          ·{" "}
          <a href="https://creativecommons.org/licenses/by-sa/4.0/">
            CC BY-SA 4.0
          </a>
        </p>
        <Model />
        <a href="https://github.com/prathmesh0077/fraud-guard">
          GitHub repository
        </a>
        {import.meta.env.VITE_APP_URL && (
          <a href={import.meta.env.VITE_APP_URL}>Live application</a>
        )}
      </main>
    );
  return (
    <>
      <aside>
        {logo}
        <nav>
          {links.map(([url, name, icon], i) => (
            <NavLink
              key={url}
              to={url}
              aria-label={i === 2 ? "Transactions and history" : name}
              title={name}
            >
              <I n={icon} />
              <span>{name}</span>
              <small>
                {["Overview", "Simulator", "History", "Batch", "Model"][i]}
              </small>
            </NavLink>
          ))}
        </nav>
        <div className="bottom">
          <NavLink to="/about">
            <I n="info" />
            About FraudGuard
          </NavLink>
          <div className="note">
            <I n="shield" />
            Simulated data
            <br />
            Educational use only
          </div>
        </div>
      </aside>
      <main>
        <header>
          <div className="mobile">{logo}</div>
          <h1>{title}</h1>
          <div className="actions">
            {path === "/" && (
              <div className="segments">
                {["Sample data", "My session"].map((s, i) => (
                  <button
                    key={s}
                    aria-pressed={guest === !!i}
                    onClick={() => setGuest(!!i)}
                  >
                    {guest === !!i && <I n="check" />}
                    {s}
                  </button>
                ))}
              </div>
            )}
            {toggle}
            {path === "/" && (
              <Link to="/simulator" className="primary btn">
                <I n="add" />
                Simulate transaction
              </Link>
            )}
          </div>
        </header>
        <Routes>
          <Route path="/" element={<Overview guest={guest} />} />
          <Route path="/simulator" element={<Simulator />} />
          <Route path="/transactions" element={<History key="history" />} />
          <Route path="/transactions/:id" element={<Detail />} />
          <Route path="/batch" element={<Upload />} />
          <Route path="/batch/:id" element={<History key="batch" />} />
          <Route path="/model" element={<Model />} />
          <Route
            path="*"
            element={
              <section>
                <h2>How FraudGuard works</h2>
                <p>{disclaimer}</p>
                <p>
                  The simulator estimates risk from transaction type and amount.
                  Sample scenarios are fictional and deliberately include high
                  values. Session records are isolated and expire after 24
                  hours.
                </p>
                <a href="https://github.com/prathmesh0077/fraud-guard">
                  GitHub repository
                </a>
              </section>
            }
          />
        </Routes>
        <footer>
          {disclaimer}
          <br />
          Derived from{" "}
          <a href="https://www.kaggle.com/datasets/ealaxi/paysim1">
            PaySim v2 by Edgar Lopez-Rojas
          </a>{" "}
          ·{" "}
          <a href="https://creativecommons.org/licenses/by-sa/4.0/">
            CC BY-SA 4.0
          </a>{" "}
          · <Link to="/about">About</Link>
        </footer>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
