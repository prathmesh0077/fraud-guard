import { useQuery, QueryClient } from "@tanstack/react-query";
export const client = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});
export const kinds = ["PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT"];
export const label = (s: string) =>
  s[0] + s.slice(1).toLowerCase().replace("_", " ");
export const num = (v: number) =>
  v.toLocaleString("en-US", { maximumFractionDigits: 2 });
export const pct = (v: number) => num(v * 100) + "%";
export type Row = {
  transaction_id: string;
  type: string;
  amount: string;
  created_at: string;
  source: string;
  day: number;
  model_version: string;
  flagged_for_review: boolean;
  risk_score: number;
  fraud_probability: number;
  decision_threshold: number;
  warnings: string[];
  explanation: {
    effects: Record<string, number>;
    base: number;
    margin: number;
    text: string;
  };
};
export type Page = { items: Row[]; next?: string };
const base = import.meta.env.VITE_API_BASE_URL || "/api/v1";
let pending: Promise<string> | undefined;
async function session() {
  for (let i = 0; i < 3; i++) {
    const r = await fetch(base + "/sessions", {
      method: "POST",
      signal: AbortSignal.timeout(30000),
    });
    if (r.ok) {
      const { token } = await r.json();
      sessionStorage.setItem("guest", token);
      return token as string;
    }
    if (r.status < 500) throw Error("Session limit reached. Try later.");
    await new Promise((resolve) => setTimeout(resolve, 2500));
  }
  throw Error("The server is still starting. Please try again.");
}
export async function api<T>(
  path: string,
  body?: string,
  key?: string,
): Promise<T> {
  const token =
    sessionStorage.getItem("guest") ||
    (await (pending ??= session().finally(() => (pending = undefined))));
  const r = await fetch(base + path, {
    method: body ? "POST" : path === "/sessions/current" ? "DELETE" : "GET",
    headers: {
      Authorization: "Bearer " + token,
      ...(body
        ? {
            "Content-Type":
              path === "/batches" ? "text/csv" : "application/json",
            "Idempotency-Key":
              key || crypto.getRandomValues(new Uint32Array(4)).join("-"),
          }
        : {}),
    },
    body,
    signal: AbortSignal.timeout(60000),
  });
  if (r.status === 401) {
    sessionStorage.removeItem("guest");
    client.removeQueries({ queryKey: ["guest"] });
  }
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => null))?.message ||
        "Service unavailable. Try again.",
    );
  return path.endsWith("/export") ? ((await r.text()) as T) : r.json();
}
export function useGuest<T>(path: string, enabled = true) {
  return useQuery({
    queryKey: ["guest", path],
    queryFn: () => api<T>(path),
    enabled,
    staleTime: 0,
  });
}
export function useStatic<T>(file: string) {
  return useQuery<T>({
    queryKey: [file],
    queryFn: async () => {
      const r = await fetch("/" + file + ".json");
      return r.json();
    },
    staleTime: Infinity,
  });
}
