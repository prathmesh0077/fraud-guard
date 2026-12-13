import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AreaChart,
  Area,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
} from "recharts";
import { useStatic, useGuest, num, kinds, label, pct, Row, Page } from "./api";
import { I, Rows, State } from "./ui";
const colors = [
  "var(--brand)",
  "var(--purple)",
  "var(--green)",
  "var(--orange)",
  "var(--aqua)",
];
type Bucket = {
  bucket: string;
  total: number;
  flagged: number;
  volume: number;
};
function aggregate(rows: Row[], bucket: string) {
  return {
    bucket,
    total: rows.length,
    flagged: rows.filter((r) => r.flagged_for_review).length,
    volume: rows.reduce((v, r) => v + +r.amount, 0),
  };
}
export function Overview({ guest }: { guest: boolean }) {
  const [period, setPeriod] = useState(14);
  const [hours, setHours] = useState(24);
  const sample = useStatic<Row[]>("samples");
  const path = (s: string) => "/analytics/" + s + "?hours=" + hours;
  const series = useGuest<Bucket[]>(path("timeseries"), guest);
  const types = useGuest<Bucket[]>(path("types"), guest);
  const risk = useGuest<Bucket[]>(path("risk-distribution"), guest);
  const recent = useGuest<Page>("/transactions?limit=5", guest);
  const loading = (guest ? [series, types, risk, recent] : [sample]).find(
    (q) => !q.data,
  );
  if (loading) return <State error={loading.error} />;
  const rows = (sample.data || []).filter((r) => r.day >= 14 - period);
  const points = guest
    ? series.data!.map((b) => ({
        ...b,
        bucket: new Date(b.bucket).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      }))
    : Array.from({ length: period }, (_, i) =>
        aggregate(
          rows.filter((r) => r.day === 14 - period + i),
          "Day " + (15 - period + i),
        ),
      );
  const mix = kinds.map((t, i) => ({
    ...((guest
      ? types.data!.find((b) => b.bucket === t)
      : aggregate(
          rows.filter((r) => r.type === t),
          t,
        )) || aggregate([], t)),
    name: label(t),
    color: colors[i],
  }));
  const histogram = Array.from({ length: 10 }, (_, i) => ({
    name: String(i * 10),
    total: guest
      ? risk.data!.find((b) => +b.bucket === i)?.total || 0
      : rows.filter((r) => Math.min(9, Math.floor(r.risk_score / 10)) === i)
          .length,
  }));
  const sum = (key: "total" | "flagged" | "volume") =>
    points.reduce((a, b) => a + Number(b[key]), 0);
  const total = sum("total"),
    flagged = sum("flagged");
  const stats = [
    ["Transactions", num(total), "receipt_long", "total"],
    ["Flagged for review", num(flagged), "flag", "flagged"],
    ["Review rate", pct(flagged / (total || 1)), "percent", "rate"],
    [
      "Total volume",
      Intl.NumberFormat("en", {
        notation: "compact",
        maximumFractionDigits: 2,
      }).format(sum("volume")),
      "account_balance_wallet",
      "volume",
    ],
  ];
  const range = (
    <select
      aria-label="Time range"
      value={guest ? hours : period}
      onChange={(e) => (guest ? setHours : setPeriod)(+e.target.value)}
    >
      {(guest ? [24, 12, 6, 1] : [14, 7, 3]).map((n) => (
        <option key={n} value={n}>
          Last {n} {guest ? (n === 1 ? "hour" : "hours") : "days"}
        </option>
      ))}
    </select>
  );
  if (!total)
    return (
      <section>
        {range}
        <State>
          Your session has no transactions in this period.{" "}
          <Link to="/simulator">Simulate a transaction</Link>
        </State>
      </section>
    );
  return (
    <>
      <div className="stats">
        {stats.map(([title, value, icon, line], i) => (
          <section key={title}>
            <div className="flex items-center gap-3">
              <span className={"bubble c" + i}>
                <I n={icon} />
              </span>
              {title}
            </div>
            <div className="between">
              <strong>{value}</strong>
              <div
                style={{ width: "40%", height: 43 }}
                inert
                aria-hidden="true"
              >
                <ResponsiveContainer>
                  <AreaChart
                    accessibilityLayer={false}
                    data={points.map((p) => ({
                      ...p,
                      rate: p.flagged / p.total,
                    }))}
                  >
                    <Area
                      dataKey={line}
                      type="monotone"
                      stroke={colors[[0, 3, 1, 2][i]]}
                      fill={colors[[0, 3, 1, 2][i]]}
                      fillOpacity={0.11}
                      strokeWidth={2}
                      isAnimationActive={false}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>
        ))}
      </div>
      <div className="charts">
        <section>
          <div className="between">
            <h2>Transaction activity</h2>
            {range}
          </div>
          <div className="legend">
            <span>
              <i />
              Transactions
            </span>
            <span>
              <i style={{ background: "var(--orange)" }} />
              Flagged for review
            </span>
          </div>
          <div className="graph">
            <ResponsiveContainer>
              <AreaChart data={points} margin={{ right: 12, top: 10 }}>
                <defs>
                  <linearGradient id="blueArea" x1="0" y1="0" x2="0" y2="1">
                    <stop
                      offset="0"
                      stopColor="var(--brand)"
                      stopOpacity=".24"
                    />
                    <stop
                      offset="1"
                      stopColor="var(--brand)"
                      stopOpacity=".01"
                    />
                  </linearGradient>
                </defs>
                <CartesianGrid
                  vertical={false}
                  stroke="var(--line)"
                  strokeDasharray="4 4"
                />
                <XAxis
                  tickMargin={10}
                  minTickGap={12}
                  dataKey="bucket"
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis width={39} axisLine={false} tickLine={false} />
                <Tooltip />
                <Area
                  type="monotone"
                  name="Transactions"
                  dataKey="total"
                  strokeWidth={3}
                  stroke="var(--brand)"
                  fill="url(#blueArea)"
                  dot={points.length === 1}
                  isAnimationActive={false}
                />
                <Area
                  name="Flagged"
                  type="monotone"
                  dataKey="flagged"
                  strokeWidth={2.5}
                  stroke="var(--orange)"
                  fillOpacity={0.08}
                  fill="var(--orange)"
                  dot={points.length === 1}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <details>
            <summary>Activity data</summary>
            {points.map((p) => (
              <p key={p.bucket}>
                {p.bucket} · {p.total} transactions · {p.flagged} flagged
              </p>
            ))}
          </details>
        </section>
        <section>
          <h2>Transaction types</h2>
          <div className="mix">
            <div className="donut">
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={mix}
                    dataKey="total"
                    innerRadius="72%"
                    outerRadius="98%"
                    paddingAngle={2}
                    stroke="none"
                    startAngle={90}
                    endAngle={-270}
                    isAnimationActive={false}
                  >
                    {mix.map((m) => (
                      <Cell key={m.name} fill={m.color} />
                    ))}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
              <div>
                <strong>{num(total)}</strong>
                <small>Total</small>
              </div>
            </div>
            <div className="key">
              {mix.map((m) => (
                <div key={m.name}>
                  <span>
                    <i style={{ background: m.color }} />
                    {m.name}
                  </span>
                  <b>{((100 * m.total) / total).toFixed(1)}%</b>
                </div>
              ))}
            </div>
          </div>
          <details>
            <summary>Review rate by type</summary>
            {mix.map((m) => (
              <p key={m.name}>
                {m.name} · {m.total ? pct(m.flagged / m.total) : "No records"}
              </p>
            ))}
          </details>
        </section>
      </div>
      <section>
        <div className="between">
          <h2>Recent transactions</h2>
          <Link
            className="btn"
            to={"/transactions" + (guest ? "" : "?sample=1")}
          >
            View all <I n="arrow_forward" />
          </Link>
        </div>
        <Rows
          rows={
            guest
              ? recent.data!.items.filter(
                  (r) =>
                    Date.parse(r.created_at) >= Date.now() - hours * 3600000,
                )
              : rows.slice(-5).reverse()
          }
        />
      </section>
      <section>
        <h2>Risk distribution</h2>
        <p>Transaction count by lower bound of each 10-point score range.</p>
        <div className="graph">
          <ResponsiveContainer>
            <BarChart data={histogram}>
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar
                dataKey="total"
                fill="var(--brand)"
                radius={[6, 6, 0, 0]}
                isAnimationActive={false}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <details>
          <summary>Score data</summary>
          {histogram.map((h) => (
            <p key={h.name}>
              {h.name}+ · {h.total}
            </p>
          ))}
        </details>
      </section>
    </>
  );
}
