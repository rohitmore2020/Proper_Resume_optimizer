"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiFetch } from "@/lib/api";
import type { CandidateSummary } from "@/types";

export default function RecruiterCandidatesPage() {
  const [candidates, setCandidates] = useState<CandidateSummary[]>([]);
  const [search, setSearch] = useState("");
  const [skill, setSkill] = useState("");
  const [minExp, setMinExp] = useState("");

  const loadCandidates = useCallback(async () => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (skill.trim()) params.set("skill", skill.trim());
    if (minExp.trim()) params.set("min_experience", minExp.trim());
    const data = await apiFetch<CandidateSummary[]>(`/candidates?${params.toString()}`);
    setCandidates(data);
  }, [search, skill, minExp]);

  useEffect(() => {
    loadCandidates().catch(() => {});
  }, [loadCandidates]);

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Candidate Directory</h1>
          <p className="text-sm text-slate-500 mt-1">
            Search and filter applicants by skills, experience, and job role.
          </p>
        </div>

        <Card>
          <CardContent className="pt-6">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
              <Input
                placeholder="Search name, email, or job..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <Input
                placeholder="Filter by skill (e.g. FastAPI)"
                value={skill}
                onChange={(e) => setSkill(e.target.value)}
              />
              <Input
                type="number"
                min={0}
                placeholder="Min. years experience"
                value={minExp}
                onChange={(e) => setMinExp(e.target.value)}
              />
              <Button onClick={loadCandidates}>
                <Search className="h-4 w-4" />
                Filter
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Matching Candidates ({candidates.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {candidates.length === 0 ? (
              <p className="text-sm text-slate-500 py-8 text-center">No candidates found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-3 pr-4">Candidate</th>
                      <th className="py-3 pr-4">Job</th>
                      <th className="py-3 pr-4">Exp.</th>
                      <th className="py-3 pr-4">Skills</th>
                      <th className="py-3 pr-4">Score</th>
                      <th className="py-3 pr-4">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {candidates.map((c) => (
                      <tr key={c.application_id}>
                        <td className="py-3 pr-4">
                          <p className="font-medium text-slate-900">{c.full_name}</p>
                          <p className="text-xs text-slate-500">{c.email}</p>
                        </td>
                        <td className="py-3 pr-4">{c.job_title}</td>
                        <td className="py-3 pr-4">{c.experience_years} yr(s)</td>
                        <td className="py-3 pr-4">
                          <div className="flex flex-wrap gap-1">
                            {c.skills.slice(0, 4).map((s) => (
                              <Badge key={s} variant="outline">{s}</Badge>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 pr-4">
                          {c.overall_score !== null && c.overall_score !== undefined
                            ? `${c.overall_score}%`
                            : "—"}
                        </td>
                        <td className="py-3 pr-4">
                          <Link
                            href={`/recruiter/candidates/${c.application_id}`}
                            className="text-xs font-medium text-indigo-600 hover:underline"
                          >
                            Open →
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
