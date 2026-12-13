import { useState } from "react";
import {
  LineChart,
  Line,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { num, pct, useStatic } from "./api";
import { State } from "./ui";
type Metrics = {
  precision: number;
  recall: number;
  f1: number;
  ap: number;
  matrix: number[];
  rows: number;
  prevalence: number;
  roc: number;
  brier: number;
};
type Point = { threshold: number; alerts: number } & Metrics;
type Report = {
  algorithm: string;
  version: string;
  trained: string;
  selected: string;
  threshold: number;
  calibration: string;
  test: Metrics;
  sensitivity: Metrics;
  thresholds: Point[];
  importance: Record<string, number>;
  candidates: { name: string; ap: number }[];
  curve: Record<string, number>[];
  reliability: Record<string, number>[];
  splits: { rows: number; positives: number; last_step: number }[];
  examples: {
    amount: number;
    type: string;
    label: number;
    flagged: boolean;
    score: number;
  }[];
};
export function Model() {
  const { data: d, error } = useStatic<Report>("metrics");
  const [index, setIndex] = useState<number>();
  if (!d) return <State error={error} />;
  const t = d.test;
  const i = index ?? d.thresholds.findIndex((p) => p.threshold === d.threshold);
  const point = d.thresholds[i];
  return (
    <>
      <section>
        <h2>
          {d.algorithm} {d.version} · PaySim
        </h2>
        <p>
          Trained {d.trained.slice(0, 10)} · {d.selected} · {pct(d.threshold)}{" "}
          review threshold · {d.calibration} calibration
        </p>
        <p>
          Only amount and transaction type enter the model. Validation log loss
          favored the original probabilities. Fraud-only time steps distort
          prevalence, so estimates may be unreliable.
        </p>
        <details>
          <summary>Chronological partitions</summary>
          {d.splits.map((s, i) => (
            <p key={i}>
              {
                [
                  "Training",
                  "Model validation",
                  "Calibration",
                  "Threshold validation",
                  "Locked test",
                ][i]
              }{" "}
              through step {s.last_step} · {num(s.rows)} rows · {s.positives}{" "}
              positives
            </p>
          ))}
        </details>
      </section>
      <h2>
        Locked test · {num(t.rows)} rows · {pct(t.prevalence)} fraud
      </h2>
      <div className="stats">
        {[
          ["Precision", t.precision],
          ["Recall", t.recall],
          ["F1 score", t.f1],
          ["PR-AUC (average precision)", t.ap],
        ].map(([k, v]) => (
          <section key={k}>
            {k}
            <strong>{(+v).toFixed(4)}</strong>
          </section>
        ))}
      </div>
      <div className="pair">
        <section>
          <h2>Confusion matrix</h2>
          <div className="matrix">
            {t.matrix.map((n, j) => (
              <div className={j === 0 || j === 3 ? "ok" : "warn"} key={j}>
                {
                  [
                    "True negatives",
                    "False positives",
                    "False negatives",
                    "True positives",
                  ][j]
                }
                <strong>{num(n)}</strong>
              </div>
            ))}
          </div>
          <p>
            Excluding fraud-only steps gives F1 {d.sensitivity.f1.toFixed(4)}.
            ROC-AUC {t.roc.toFixed(4)} · Brier {t.brier.toFixed(5)} on the full
            test.
          </p>
        </section>
        <section>
          <h2>Global SHAP importance</h2>
          <p>
            Mean absolute contribution in raw model units across 3,000 randomly
            selected test rows.
          </p>
          {Object.entries(d.importance).map(([k, v]) => (
            <div key={k}>
              <div className="between">
                {k}
                <b>{v.toFixed(3)}</b>
              </div>
              <div className="track">
                <div
                  style={{
                    width:
                      (100 * v) / Math.max(...Object.values(d.importance)) +
                      "%",
                  }}
                />
              </div>
            </div>
          ))}
        </section>
      </div>
      <div className="pair">
        {[d.curve, d.reliability].map((data, j) => {
          const x = j ? "expected" : "recall",
            y = j ? "observed" : "precision";
          return (
            <section key={x}>
              <h2>{j ? "Calibration" : "Precision and recall"}</h2>
              <p>
                Horizontal axis shows {x}, vertical shows {y}.
              </p>
              <div className="graph">
                <ResponsiveContainer>
                  <LineChart data={data}>
                    <CartesianGrid stroke="var(--line)" />
                    <XAxis type="number" dataKey={x} tickFormatter={pct} />
                    <YAxis tickFormatter={pct} />
                    <Tooltip />
                    <Line
                      dataKey={y}
                      stroke="var(--primary)"
                      strokeWidth={2}
                      dot={!!j}
                      isAnimationActive={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <details>
                <summary>Chart data</summary>
                {data.map((r, k) => (
                  <p key={k}>
                    {x} {pct(r[x])} · {y} {pct(r[y])}
                  </p>
                ))}
              </details>
            </section>
          );
        })}
      </div>
      <section>
        <h2>Threshold explorer · validation only</h2>
        <p>Explore observed cutoffs without changing the deployed rule.</p>
        <label>
          Review at {pct(point.threshold)}
          <input
            type="range"
            min="0"
            max={d.thresholds.length - 1}
            value={i}
            onChange={(e) => setIndex(+e.target.value)}
          />
        </label>
        <div className="between">
          <b>
            Precision {pct(point.precision)} · Recall {pct(point.recall)} · F1{" "}
            {point.f1.toFixed(3)} · {num(point.alerts)} alerts
          </b>
          <button onClick={() => setIndex(undefined)}>Reset threshold</button>
        </div>
      </section>
      <div className="pair">
        <section>
          <h2>Validation average precision</h2>
          {d.candidates.map((c) => (
            <div className="between batch" key={c.name}>
              {c.name}
              {c.name === d.selected ? " · selected" : ""}
              <b>{c.ap.toFixed(5)}</b>
            </div>
          ))}
        </section>
        <section>
          <h2>Test examples</h2>
          {d.examples.map((e, j) => (
            <p key={j}>
              {e.type} · {num(e.amount)} units · {num(e.score)} / 100
              <br />
              {e.label ? "Fraud" : "Legitimate"} ·{" "}
              {e.flagged ? "Flagged for review" : "Below threshold"}
            </p>
          ))}
          <a href="/metrics.json" download>
            Download report
          </a>
        </section>
      </div>
    </>
  );
}
