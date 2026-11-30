"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useState } from "react";
import { ChartColumn } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, EmptyState, ErrorState, NotFoundState, PageHeader, Skeleton } from "@/components/app/ui";
import { api } from "@/lib/api";
import { naira, percent } from "@/lib/format";
import { businessPath } from "@/lib/site";
import { useLoad } from "@/lib/useLoad";

type Analytics = {
  total_conversations: number;
  escalation_rate: number;
  activity: { date: string; total: number; unique: number }[];
  response_time: { ai_avg_seconds: number; manual_avg_seconds: number };
  token_spend: { date: string; tokens: number }[];
  satisfaction: { thumbs_up: number; thumbs_down: number };
  top_products: { product_id: string | null; name: string; quantity: number; revenue_kobo: number }[];
};

// One series per chart, so one colour (validated against the light surface) and no legend.
const MARK = "#C93D1B";
const RANGES = [7, 30, 90];

const day = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-NG", { day: "numeric", month: "short" });
const duration = (s: number) => (!s ? "—" : s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.round(s / 60)} min` : `${(s / 3600).toFixed(1)} h`);

/** Fill in days with no activity, so gaps show as zero instead of being skipped. */
function everyDay<T extends { date: string }>(rows: T[], days: number, empty: (date: string) => T): T[] {
  const byDate = new Map(rows.map((r) => [r.date, r]));
  const out: T[] = [];
  for (let i = days - 1; i >= 0; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    const key = d.toLocaleDateString("en-CA"); // YYYY-MM-DD in local time
    out.push(byDate.get(key) ?? empty(key));
  }
  return out;
}

export default function AnalyticsPage() {
  const { id } = useParams<{ id: string }>();
  const [days, setDays] = useState(30);
  const [state, reload] = useLoad(useCallback(() => api<Analytics>(`/businesses/${id}/analytics?days=${days}`), [id, days]));

  const header = (
    <PageHeader
      title="Analytics"
      subtitle="How your agent and your customers are doing."
      action={
        <div className="flex gap-1 rounded-lg border border-line p-1" role="tablist" aria-label="Date range">
          {RANGES.map((r) => (
            <button
              key={r}
              type="button"
              role="tab"
              aria-selected={days === r}
              onClick={() => setDays(r)}
              className={`rounded-md px-3 py-1 text-sm font-medium ${days === r ? "bg-ink text-white" : "text-ink hover:bg-mist"}`}
            >
              {r} days
            </button>
          ))}
        </div>
      }
    />
  );

  if (state.status === "loading")
    return (
      <div className="mx-auto w-full max-w-6xl space-y-6">
        {header}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }, (_, i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  if (state.status === "error")
    return (
      <div className="mx-auto w-full max-w-6xl space-y-6">
        {header}
        {state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />}
      </div>
    );

  const a = state.data;
  const rated = a.satisfaction.thumbs_up + a.satisfaction.thumbs_down;
  const activity = everyDay(a.activity, days, (date) => ({ date, total: 0, unique: 0 }));
  const tokens = everyDay(a.token_spend, days, (date) => ({ date, tokens: 0 }));
  const topMax = Math.max(1, ...a.top_products.map((p) => p.revenue_kobo));

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6">
      {header}

      {a.total_conversations === 0 && a.top_products.length === 0 ? (
        <EmptyState
          icon={<ChartColumn className="h-8 w-8" aria-hidden />}
          title="Not enough data yet"
          text={`No conversations in the last ${days} days. Once customers start messaging, their trends show up here.`}
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Tile label="Conversations" value={a.total_conversations.toLocaleString()} note={`New in the last ${days} days`} />
            <Tile label="Escalation rate" value={percent(a.escalation_rate)} note="Chats handed to you" />
            <Tile
              label="Customer satisfaction"
              value={rated ? percent(a.satisfaction.thumbs_up / rated) : "—"}
              note={rated ? `${a.satisfaction.thumbs_up} 👍 · ${a.satisfaction.thumbs_down} 👎` : "No ratings yet"}
            />
            <Tile
              label="Average reply time"
              value={duration(a.response_time.ai_avg_seconds)}
              note={`AI agent · yours: ${duration(a.response_time.manual_avg_seconds)}`}
            />
          </div>

          <ChartCard title="Conversations per day" note="New conversations started each day.">
            <DailyBars data={activity.map((r) => ({ date: r.date, value: r.total }))} unit="conversations" />
          </ChartCard>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <div className="flex items-baseline justify-between gap-3">
                <h2 className="font-semibold text-ink">Top products</h2>
                <Link href={businessPath(id, "products")} className="text-sm font-medium text-coral hover:text-coral-hover">
                  Products
                </Link>
              </div>
              <p className="text-sm text-slate">By money taken in paid orders.</p>
              {a.top_products.length === 0 ? (
                <p className="mt-6 text-sm text-slate">No paid orders in this period.</p>
              ) : (
                <ol className="mt-5 space-y-4">
                  {a.top_products.map((p) => (
                    <li key={p.product_id ?? p.name}>
                      <div className="flex justify-between gap-3 text-sm">
                        <span className="truncate font-medium text-ink">{p.name}</span>
                        <span className="shrink-0 text-ink">
                          {naira(p.revenue_kobo)} <span className="text-slate">· {p.quantity} sold</span>
                        </span>
                      </div>
                      <div className="mt-1.5 h-2 rounded-full bg-mist">
                        <div className="h-2 rounded-full" style={{ width: `${(p.revenue_kobo / topMax) * 100}%`, background: MARK }} />
                      </div>
                    </li>
                  ))}
                </ol>
              )}
            </Card>

            <ChartCard title="AI usage per day" note="Tokens the agent used: what your replies cost to generate.">
              <DailyBars data={tokens.map((r) => ({ date: r.date, value: r.tokens }))} unit="tokens" height={200} />
            </ChartCard>
          </div>
        </>
      )}
    </div>
  );
}

function Tile({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <Card className="p-5">
      <p className="text-sm text-slate">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight text-ink">{value}</p>
      <p className="mt-1 text-xs text-slate">{note}</p>
    </Card>
  );
}

function ChartCard({ title, note, children }: { title: string; note: string; children: React.ReactNode }) {
  return (
    <Card className="p-5">
      <h2 className="font-semibold text-ink">{title}</h2>
      <p className="text-sm text-slate">{note}</p>
      <div className="mt-4">{children}</div>
    </Card>
  );
}

function DailyBars({ data, unit, height = 240 }: { data: { date: string; value: number }[]; unit: string; height?: number }) {
  const total = data.reduce((s, d) => s + d.value, 0);
  return (
    <figure>
      <div style={{ height }} role="img" aria-label={`${total.toLocaleString()} ${unit} over ${data.length} days, one bar per day`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: -12 }} barCategoryGap={2}>
            <CartesianGrid vertical={false} stroke="#E6E9F0" />
            <XAxis dataKey="date" tickFormatter={day} tick={{ fontSize: 11, fill: "#475069" }} axisLine={false} tickLine={false} minTickGap={24} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#475069" }} axisLine={false} tickLine={false} width={44} />
            <Tooltip
              cursor={{ fill: "#F4F6FA" }}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <div className="rounded-lg border border-line bg-white px-3 py-2 text-xs shadow-md">
                    <p className="text-slate">{day(String(payload[0].payload.date))}</p>
                    <p className="font-semibold text-ink">
                      {Number(payload[0].value).toLocaleString()} {unit}
                    </p>
                  </div>
                ) : null
              }
            />
            <Bar dataKey="value" fill={MARK} radius={[4, 4, 0, 0]} maxBarSize={28} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      {/* Table view of the same numbers, for screen readers. */}
      <table className="sr-only">
        <caption>{unit} per day</caption>
        <tbody>
          {data.map((d) => (
            <tr key={d.date}>
              <th scope="row">{d.date}</th>
              <td>{d.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
