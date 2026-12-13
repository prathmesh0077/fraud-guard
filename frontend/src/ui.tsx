import { Link } from "react-router-dom";
import { Row, num, label, pct } from "./api";
import { ReactNode } from "react";
export const I = ({ n }: { n: string }) => (
  <span className="material-symbols-outlined" aria-hidden="true">
    {n}
  </span>
);
export function State({
  error,
  children,
}: {
  error?: Error | null;
  children?: ReactNode;
}) {
  return (
    <div className="state" role="status">
      {error ? (
        <>
          {error.message}{" "}
          <button onClick={() => location.reload()}>Retry</button>
        </>
      ) : (
        children || "Loading… The demo server may take a minute to start."
      )}
    </div>
  );
}
export function Badge({ row }: { row: Row }) {
  return (
    <span className={"badge " + (row.flagged_for_review ? "warn" : "ok")}>
      <I n={row.flagged_for_review ? "flag" : "check_circle"} />
      {row.flagged_for_review ? "Flagged for review" : "Below threshold"}
    </span>
  );
}
export function Rows({ rows }: { rows: Row[] }) {
  if (!rows.length)
    return (
      <State>
        No matching transactions. <Link to="/simulator">Open simulator</Link>
      </State>
    );
  return (
    <div className="rows">
      <div className="row head">
        <span>Transaction ID</span>
        <span>Type</span>
        <span>Amount</span>
        <span>Risk score</span>
        <span>Review status</span>
        <span>Time</span>
        <span>Source</span>
      </div>
      {rows.map((r) => (
        <Link
          key={r.transaction_id}
          to={"/transactions/" + r.transaction_id}
          className="row"
        >
          <b>{r.transaction_id.slice(0, 8)}</b>
          <span className="flex gap-2 items-center">
            <I
              n={
                r.type === "TRANSFER"
                  ? "swap_horiz"
                  : r.type === "CASH_IN"
                    ? "south_west"
                    : r.type === "CASH_OUT"
                      ? "north_east"
                      : "credit_card"
              }
            />
            {label(r.type)}
          </span>
          <span>{num(+r.amount)}</span>
          <span>
            {r.risk_score.toFixed(2)} <small>/ 100</small>
          </span>
          <span>
            <Badge row={r} />
          </span>
          <span>
            {r.created_at
              ? new Date(r.created_at).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })
              : "Day " + (r.day + 1)}
          </span>
          <span>{r.source || "Sample"}</span>
          <I n="chevron_right" />
        </Link>
      ))}
    </div>
  );
}
export function Result({ r }: { r: Row }) {
  const e = r.explanation;
  return (
    <section>
      <div className="between">
        <h2>Risk assessment</h2>
        <Badge row={r} />
      </div>
      <p>
        {label(r.type)} · {num(+r.amount)} units
      </p>
      <div className="score">
        {r.risk_score.toFixed(2)} <small>/ 100</small>
      </div>
      <div className="track">
        <div style={{ width: r.risk_score + "%" }} />
        <i style={{ left: r.decision_threshold * 100 + "%" }} />
      </div>
      <p>
        Estimated probability {pct(r.fraud_probability)} · Review threshold{" "}
        {pct(r.decision_threshold)}
      </p>
      {r.warnings.length > 0 && (
        <p className="warning">
          Outside the training range. This estimate may be unreliable.
        </p>
      )}
      <h3>What influenced the score?</h3>
      {Object.entries(e.effects).map(([name, v]) => (
        <div key={name}>
          <div className="between">
            <span>{name}</span>
            <b>
              {v > 0 ? "+" : ""}
              {v.toFixed(3)}
            </b>
          </div>
          <div className="track effect">
            <i />
            <div
              style={{
                width:
                  (Math.abs(v) * 49) /
                    Math.max(...Object.values(e.effects).map(Math.abs), 0.01) +
                  "%",
                float: v > 0 ? "left" : "right",
                [v > 0 ? "marginLeft" : "marginRight"]: "50%",
                background: v > 0 ? "var(--terracotta)" : "var(--primary)",
              }}
            />
          </div>
        </div>
      ))}
      <p>{e.text}</p>
      <details>
        <summary>SHAP details · {r.model_version}</summary>Baseline{" "}
        {e.base.toFixed(4)} plus contributions gives raw margin{" "}
        {e.margin.toFixed(4)}. Contributions explain model behavior in raw
        units. They do not show causation or percentage points.
      </details>
    </section>
  );
}
