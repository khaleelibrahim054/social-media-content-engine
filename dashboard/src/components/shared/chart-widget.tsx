"use client";

import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState } from "./state-notes";
import { CHART_COLORS } from "@/constants/chart-colors";

export interface ChartSeries {
  key: string;
  label: string;
  color: string;
}

interface ChartWidgetProps {
  kind: "line" | "bar";
  data: readonly Record<string, string | number | null>[];
  xKey: string;
  series: readonly ChartSeries[];
  title: string;
  emptyMessage: string;
  height?: number;
}

/** The one chart widget — the only file that imports recharts. */
export function ChartWidget({ kind, data, xKey, series, title, emptyMessage, height = 260 }: ChartWidgetProps) {
  if (data.length === 0) return <EmptyState message={emptyMessage} />;
  const common = (
    <>
      <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
      <XAxis dataKey={xKey} tick={{ fontSize: 12, fill: CHART_COLORS.axis }} />
      <YAxis tick={{ fontSize: 12, fill: CHART_COLORS.axis }} width={48} />
      <Tooltip />
      <Legend />
    </>
  );
  return (
    <figure aria-label={title} className="w-full min-w-0">
      <figcaption className="mb-2 text-sm font-medium">{title}</figcaption>
      <div style={{ height }}>
        <ResponsiveContainer width="100%" height="100%">
          {kind === "line" ? (
            <LineChart data={[...data]}>
              {common}
              {series.map((s) => <Line key={s.key} type="monotone" dataKey={s.key} name={s.label} stroke={s.color} strokeWidth={2} dot={false} />)}
            </LineChart>
          ) : (
            <BarChart data={[...data]}>
              {common}
              {series.map((s) => <Bar key={s.key} dataKey={s.key} name={s.label} fill={s.color} />)}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
