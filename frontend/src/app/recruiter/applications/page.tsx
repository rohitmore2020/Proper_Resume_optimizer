"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { apiFetch } from "@/lib/api";
import type { Application, ApplicationStatus, Job } from "@/types";

const STATUSES: ApplicationStatus[] = [
  "submitted",
  "reviewed",
  "shortlisted",
  "interview",
  "rejected",
];

export default function RecruiterApplicationsPage() {
  const { showToast } = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [apps, setApps] = useState<Application[]>([]);

  useEffect(() => {
    apiFetch<Job[]>("/jobs?mine=true")
      .then((data) => {
        setJobs(data);
        if (data[0]) setSelectedJobId(data[0].id);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedJobId) return;
    apiFetch<Application[]>(`/applications/job/${selectedJobId}`)
      .then(setApps)
      .catch(() => setApps([]));
  }, [selectedJobId]);

  const updateStatus = async (appId: number, status: ApplicationStatus) => {
    try {
      const updated = await apiFetch<Application>(`/applications/${appId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setApps((prev) => prev.map((a) => (a.id === appId ? updated : a)));
      showToast("Application status updated.");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Update failed", "error");
    }
  };

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Applications</h1>
            <p className="text-sm text-slate-500 mt-1">
              Review applicants and manually update pipeline stages.
            </p>
          </div>
          <select
            value={selectedJobId || ""}
            onChange={(e) => setSelectedJobId(Number(e.target.value))}
            className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.title} ({j.application_count})
              </option>
            ))}
          </select>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Applicants</CardTitle>
          </CardHeader>
          <CardContent>
            {apps.length === 0 ? (
              <p className="text-sm text-slate-500 py-8 text-center">
                No applications received for this job yet.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-3 pr-4">Candidate</th>
                      <th className="py-3 pr-4">Match Score</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3 pr-4">Applied</th>
                      <th className="py-3 pr-4">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {apps.map((a) => (
                      <tr key={a.id}>
                        <td className="py-3 pr-4">
                          <p className="font-medium text-slate-900">{a.candidate_name}</p>
                          <p className="text-xs text-slate-500">{a.candidate_email}</p>
                        </td>
                        <td className="py-3 pr-4">
                          <Badge variant="indigo">
                            {a.overall_score !== null && a.overall_score !== undefined
                              ? `${a.overall_score}%`
                              : "—"}
                          </Badge>
                        </td>
                        <td className="py-3 pr-4">
                          <select
                            value={a.status}
                            onChange={(e) =>
                              updateStatus(a.id, e.target.value as ApplicationStatus)
                            }
                            className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs capitalize"
                          >
                            {STATUSES.map((s) => (
                              <option key={s} value={s}>
                                {s}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="py-3 pr-4 text-slate-500">
                          {new Date(a.created_at).toLocaleDateString()}
                        </td>
                        <td className="py-3 pr-4">
                          <Link
                            href={`/recruiter/candidates/${a.id}`}
                            className="text-xs font-medium text-indigo-600 hover:underline"
                          >
                            View Details →
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
