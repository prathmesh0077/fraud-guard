import { useRef, useState } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  client,
  api,
  Row,
  Page,
  useGuest,
  useStatic,
  kinds,
  label,
} from "./api";
import { Rows, Result, State, I } from "./ui";
const amount = z.string().regex(/^\d{1,9}(\.\d{1,2})?$/);
export const inputs = z.object({ type: z.enum(kinds), amount });
function useSubmit<T>(path: string) {
  const last = useRef({ value: "", key: "" });
  return useMutation({
    mutationFn: (value: string) => {
      if (last.current.value !== value || !last.current.key)
        last.current = {
          value,
          key: crypto.getRandomValues(new Uint32Array(4)).join("-"),
        };
      return api<T>(path, value, last.current.key);
    },
    onSuccess: () => {
      last.current.key = "";
      client.invalidateQueries({ queryKey: ["guest"] });
    },
  });
}
export function Simulator() {
  const { register, handleSubmit, reset, watch } = useForm({
    defaultValues: { type: "TRANSFER", amount: "12500.00", balance: "" },
  });
  const { balance, amount: value } = watch();
  const send = useSubmit<Row>("/predictions");
  const samples = useStatic<Row[]>("samples");
  const preset = samples.data?.find(
    (r) => r.flagged_for_review && !r.warnings.length,
  );
  return (
    <div className="pair">
      <section>
        <h2>Transaction details</h2>
        <p>Use simulated currency units only.</p>
        <form
          onChange={() => {
            if (!send.isPending) send.reset();
          }}
          onSubmit={handleSubmit((data) =>
            send.mutate(JSON.stringify(inputs.parse(data))),
          )}
        >
          <fieldset disabled={send.isPending}>
            <label>
              Transaction type
              <select {...register("type")}>
                {kinds.map((k) => (
                  <option key={k} value={k}>
                    {label(k)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Amount
              <input inputMode="decimal" {...register("amount")} />
            </label>
            {!amount.safeParse(value).success && (
              <p className="warning">
                Enter 0 to 999999999.99 with up to two decimal places.
              </p>
            )}
            <label>
              Sender balance (optional)
              <input
                placeholder="For context only"
                inputMode="decimal"
                {...register("balance")}
              />
            </label>
            <p>Balance stays in this tab and never changes the score.</p>
            {balance &&
              (!amount.safeParse(balance).success || +balance < +value) && (
                <p className="warning">
                  {amount.safeParse(balance).success
                    ? "Amount exceeds the simulated balance."
                    : "Check your balance format."}
                </p>
              )}
            <div className="actions">
              <button
                disabled={!amount.safeParse(value).success}
                className="primary"
              >
                Analyze transaction
              </button>
              <button
                type="button"
                onClick={() => {
                  reset();
                  send.reset();
                }}
              >
                Reset
              </button>
            </div>
            <h3>Try an example</h3>
            <div className="actions">
              {[{ type: "PAYMENT", amount: "55.25" }, preset].map(
                (r, i) =>
                  r && (
                    <button
                      type="button"
                      className="outlined"
                      key={i}
                      onClick={() => {
                        reset({ type: r.type, amount: r.amount, balance: "" });
                        send.reset();
                      }}
                    >
                      {i ? "Review example" : "Small payment"}
                    </button>
                  ),
              )}
            </div>
          </fieldset>
        </form>
      </section>
      {send.data ? (
        <Result r={send.data} />
      ) : (
        <section>
          <h2>Risk assessment</h2>
          {send.isPending ? (
            <State />
          ) : (
            <div className="state">
              <I n="shield" />
              <h3>{send.error?.message || "Ready to analyze"}</h3>
              <p>
                See your score, review decision and the influence of each input.
              </p>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
export function Detail() {
  const id = useParams().id!;
  const sample = id.startsWith("FG-");
  const local = useStatic<Row[]>("samples");
  const remote = useGuest<Row>("/transactions/" + id, !sample);
  const row = sample
    ? local.data?.find((r) => r.transaction_id === id)
    : remote.data;
  return (
    <>
      <Link to={"/transactions" + (sample ? "?sample=1" : "")}>
        ← Transactions
      </Link>
      {row ? (
        <Result r={row} />
      ) : (
        <State error={sample ? local.error : remote.error}>
          {sample && local.data ? "Sample unavailable" : null}
        </State>
      )}
    </>
  );
}
type Batch = {
  id: string;
  total_rows: number;
  flagged_rows: number;
  created_at: string;
};
export function History() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const sample = params.has("sample");
  const [filters, set] = useState<Record<string, string>>({});
  const [pages, paginate] = useState<string[]>([]);
  const qs = new URLSearchParams(filters);
  if (id) qs.set("batch_id", id);
  if (pages.length) qs.set("cursor", pages.at(-1)!);
  const guest = useGuest<Page>("/transactions?" + qs, !sample);
  const all = useStatic<Row[]>("samples");
  const batch = useGuest<Batch>("/batches/" + id, !!id);
  const [err, error] = useState("");
  const offset = pages.length * 25;
  const source = sample
    ? all.data
        ?.filter(
          (r) =>
            r.transaction_id
              .toLowerCase()
              .startsWith(filters.q?.toLowerCase() || "") &&
            (!filters.type || r.type === filters.type) &&
            (!filters.flagged ||
              String(r.flagged_for_review) === filters.flagged) &&
            +r.amount >= +(filters.min_amount || 0) &&
            +r.amount <= +(filters.max_amount || 1e9) &&
            r.risk_score >= +(filters.min_risk || 0) &&
            r.risk_score <= +(filters.max_risk || 100),
        )
        .reverse()
    : undefined;
  const rows = sample ? source?.slice(offset, offset + 25) : guest.data?.items;
  const next = sample
    ? source && source.length > offset + 25
      ? "sample"
      : null
    : guest.data?.next;
  async function action() {
    try {
      if (id) {
        const csv = await api<string>("/batches/" + id + "/export");
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
        a.download = "predictions.csv";
        a.click();
        URL.revokeObjectURL(a.href);
      } else if (
        confirm("Delete all transactions and batches in this guest session?")
      ) {
        await api("/sessions/current");
        sessionStorage.removeItem("guest");
        location.replace("/transactions");
      }
    } catch (e) {
      error(String(e));
    }
  }
  return (
    <section>
      <div className="between">
        <h2>{sample ? "Sample data" : id ? "Batch results" : "My session"}</h2>
        {sample ? (
          <Link to="/transactions">My session</Link>
        ) : (
          <button onClick={action}>
            {id ? "Download results" : "Clear guest history"}
          </button>
        )}
      </div>
      {batch.data && (
        <p>
          {batch.data.total_rows} rows · {batch.data.flagged_rows} flagged for
          review
        </p>
      )}
      {!sample && (
        <p>
          History expires after 24 hours. Closing this tab may end access
          sooner.
        </p>
      )}
      {err && <p role="alert">{err}</p>}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          const f: Record<string, string> = {};
          data.forEach((v, k) => {
            if (v)
              f[k] = ["start", "end"].includes(k)
                ? new Date(String(v)).toISOString()
                : String(v);
          });
          set(f);
          paginate([]);
        }}
        onReset={() => {
          set({});
          paginate([]);
        }}
      >
        <div className="actions">
          <input
            aria-label="Transaction ID"
            name="q"
            placeholder="Search transaction ID"
            pattern={sample ? undefined : "[a-fA-F0-9\\-]{0,36}"}
          />
          <select name="type" aria-label="Type">
            <option value="">All types</option>
            {kinds.map((t) => (
              <option key={t} value={t}>
                {label(t)}
              </option>
            ))}
          </select>
          <select name="flagged" aria-label="Status">
            <option value="">All statuses</option>
            <option value="true">Flagged for review</option>
            <option value="false">Below threshold</option>
          </select>
          <button className="primary">Apply filters</button>
          <button type="reset">Clear filters</button>
        </div>
        <details>
          <summary>More filters</summary>
          <div className="actions">
            {["min_amount", "max_amount", "min_risk", "max_risk"].map((k) => (
              <label key={k}>
                {label(k)}
                <input type="number" min="0" step=".01" name={k} />
              </label>
            ))}
            {!sample && (
              <>
                <label>
                  From
                  <input type="datetime-local" name="start" />
                </label>
                <label>
                  Through
                  <input type="datetime-local" name="end" />
                </label>
                <label>
                  Source
                  <select name="source">
                    <option value="">All sources</option>
                    <option>csv</option>
                    <option>simulator</option>
                  </select>
                </label>
              </>
            )}
          </div>
        </details>
      </form>
      {rows ? (
        <Rows rows={rows} />
      ) : (
        <State error={sample ? all.error : guest.error} />
      )}
      <div className="actions">
        <button
          disabled={!pages.length}
          onClick={() => paginate(pages.slice(0, -1))}
        >
          Previous
        </button>
        Page {pages.length + 1}
        <button
          disabled={!next}
          onClick={() => next && paginate([...pages, next])}
        >
          Next
        </button>
      </div>
    </section>
  );
}
export function Upload() {
  const [file, choose] = useState<File>();
  const [error, setError] = useState("");
  const submit = useSubmit<Batch>("/batches");
  const list = useGuest<Batch[]>("/batches");
  const go = useNavigate();
  async function upload() {
    if (!file) return;
    if (file.size > 1048576 || !file.name.toLowerCase().endsWith(".csv"))
      return setError("Select a CSV up to 1 MiB.");
    try {
      const text = new TextDecoder("utf-8", { fatal: true }).decode(
        await file.arrayBuffer(),
      );
      if (!text.trim()) return setError("CSV is empty");
      const batch = await submit.mutateAsync(text);
      go("/batch/" + batch.id);
    } catch (e) {
      setError(String(e));
    }
  }
  function pick(f?: File) {
    choose(f);
    setError("");
  }
  return (
    <div className="pair">
      <section>
        <h2>Upload transactions</h2>
        <p>
          Only synthetic data. Use UTF-8 CSV with exactly two columns, type and
          amount.
        </p>
        <label
          className="drop"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            pick(e.dataTransfer.files[0]);
          }}
        >
          <I n="upload_file" />
          {file?.name || "Drop CSV here or choose a file"}
          <small>500 rows maximum · 1 MiB</small>
          <input
            type="file"
            accept=".csv"
            onChange={(e) => pick(e.target.files?.[0])}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <div className="actions">
          <button
            disabled={!file || submit.isPending}
            onClick={upload}
            className="primary"
          >
            {submit.isPending ? "Analyzing…" : "Analyze CSV"}
          </button>
          <a href="/template.csv" download>
            Download example
          </a>
        </div>
      </section>
      <section>
        <h2>Recent batches</h2>
        {list.data ? (
          list.data.length ? (
            list.data.map((b) => (
              <Link className="between batch" key={b.id} to={"/batch/" + b.id}>
                {new Date(b.created_at).toLocaleString()} · {b.total_rows} rows
                · {b.flagged_rows} flagged <I n="chevron_right" />
              </Link>
            ))
          ) : (
            <State>No batches yet.</State>
          )
        ) : (
          <State error={list.error} />
        )}
      </section>
    </div>
  );
}
