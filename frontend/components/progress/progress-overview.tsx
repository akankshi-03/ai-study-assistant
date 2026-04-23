"use client";

import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { apiClient } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { ActivityHistoryItem, ProgressOverview } from "@/types/api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function ProgressOverviewPanel() {
  const [overview, setOverview] = useState<ProgressOverview | null>(null);
  const [history, setHistory] = useState<ActivityHistoryItem[]>([]);

  useEffect(() => {
    void Promise.all([apiClient.fetchProgressOverview(), apiClient.fetchActivityHistory()]).then(
      ([nextOverview, nextHistory]) => {
        setOverview(nextOverview);
        setHistory(nextHistory);
      }
    );
  }, []);

  const chartData = useMemo(
    () =>
      history
        .filter((item) => typeof item.details.score === "number")
        .slice(0, 8)
        .reverse()
        .map((item, index) => ({
          name: `Attempt ${index + 1}`,
          score: Number(item.details.score)
        })),
    [history]
  );

  const activityMix = useMemo(() => {
    const counts = history.reduce<Record<string, number>>((accumulator, item) => {
      accumulator[item.activity_type] = (accumulator[item.activity_type] ?? 0) + 1;
      return accumulator;
    }, {});

    return Object.entries(counts).map(([name, total]) => ({ name, total }));
  }, [history]);

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-4">
        <MetricCard label="Study sessions" value={overview?.total_study_sessions ?? 0} />
        <MetricCard label="Quiz attempts" value={overview?.total_quiz_attempts ?? 0} />
        <MetricCard label="Average quiz score" value={`${overview?.average_quiz_score ?? 0}%`} />
        <MetricCard label="Best quiz score" value={`${overview?.best_quiz_score ?? 0}%`} />
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Quiz performance trend</CardTitle>
            <CardDescription>Recent scored quiz attempts.</CardDescription>
          </CardHeader>
          <CardContent className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Line dataKey="score" stroke="hsl(var(--primary))" strokeWidth={3} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Activity mix</CardTitle>
            <CardDescription>Tracked study activity by type.</CardDescription>
          </CardHeader>
          <CardContent className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={activityMix}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="hsl(var(--accent-foreground))" radius={[10, 10, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent activity</CardTitle>
          <CardDescription>Latest tracked sessions and generated outputs.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {history.map((item, index) => (
            <div className="rounded-2xl border border-border/70 bg-white p-4" key={`${item.title}-${index}`}>
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="font-semibold">{item.title}</p>
                  <p className="mt-1 text-sm text-muted-foreground">{item.activity_type}</p>
                </div>
                <p className="text-sm text-muted-foreground">{formatDate(item.occurred_at)}</p>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string | number }) {
  return (
    <Card>
      <CardContent className="p-6">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="mt-2 font-display text-4xl font-semibold">{value}</p>
      </CardContent>
    </Card>
  );
}
