"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import type { RecruiterAnalytics } from "@/types";

export default function RecruiterAnalyticsPage() {
  const [data, setData] = useState<RecruiterAnalytics | null>(null);

  useEffect(() => {
    apiFetch<RecruiterAnalytics>("/analytics/recruiter")
      .then(setData)
      .catch(() => {});
  }, []);

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Recruiter Analytics</h1>
          <p className="text-sm text-slate-500 mt-1">
            Visualize application pipeline stages and candidate match score distributions.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-4">
          {[
            ["Total Jobs", data?.total_jobs ?? 0],
            ["Total Applications", data?.total_applications ?? 0],
            ["Total Candidates", data?.total_candidates ?? 0],
            ["Avg Match Score", `${data?.average_match_score ?? 0}%`],
          ].map(([label, val]) => (
            <Card key={String(label)}>
              <CardContent className="pt-6">
                <p className="text-xs font-medium text-slate-500">{label}</p>
                <p className="mt-2 text-3xl font-bold text-slate-900">{val}</p>
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Application Status Distribution</CardTitle>
              <CardDescription>Applicants across hiring pipeline stages</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data?.application_status_distribution || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#4F46E5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Candidate Ranking Score Distribution</CardTitle>
              <CardDescription>Number of candidates by match score bucket</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data?.ranking_score_distribution || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#10B981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>
      </div>
    </DashboardShell>
  );
}
