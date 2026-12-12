"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, Download, Sparkles, X } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { apiDownload, apiFetch } from "@/lib/api";
import type { AISuggestion, Resume } from "@/types";

export default function AISuggestionsPage() {
  const { showToast } = useToast();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [versionId, setVersionId] = useState<number | null>(null);
  const [suggestions, setSuggestions] = useState<AISuggestion[]>([]);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    apiFetch<Resume[]>("/resumes")
      .then((data) => {
        setResumes(data);
        const firstVer = data[0]?.current_version_id || data[0]?.versions[0]?.id;
        if (firstVer) setVersionId(firstVer);
      })
      .catch(() => {});
  }, []);

  const loadSuggestions = useCallback(async (verId: number) => {
    try {
      const list = await apiFetch<AISuggestion[]>(`/resume-analysis/versions/${verId}/suggestions`);
      setSuggestions(list);
    } catch {
      setSuggestions([]);
    }
  }, []);

  useEffect(() => {
    if (versionId) loadSuggestions(versionId);
  }, [versionId, loadSuggestions]);

  const handleGenerate = async () => {
    if (!versionId) return;
    setGenerating(true);
    try {
      const created = await apiFetch<AISuggestion[]>("/resume-analysis/suggestions", {
        method: "POST",
        body: JSON.stringify({ resume_version_id: versionId }),
      });
      setSuggestions((prev) => [...created, ...prev]);
      showToast(`Generated ${created.length} improvement suggestions!`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to generate suggestions", "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleDecision = async (id: number, status: "accepted" | "rejected") => {
    try {
      const updated = await apiFetch<AISuggestion>(`/resume-analysis/suggestions/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setSuggestions((prev) => prev.map((s) => (s.id === id ? updated : s)));
      showToast(`Suggestion ${status}.`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Update failed", "error");
    }
  };

  return (
    <DashboardShell requiredRole="job_seeker">
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">AI Resume Suggestions</h1>
            <p className="text-sm text-slate-500 mt-1">
              Review side-by-side improvements. Accepted edits are applied when exporting your optimized PDF.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={versionId || ""}
              onChange={(e) => setVersionId(Number(e.target.value))}
              className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            >
              {resumes.map((r) =>
                r.versions.map((v) => (
                  <option key={v.id} value={v.id}>
                    {r.title} (v{v.version_number})
                  </option>
                ))
              )}
            </select>
            <Button onClick={handleGenerate} disabled={!versionId || generating}>
              <Sparkles className="h-4 w-4" />
              {generating ? "Generating..." : "Generate Suggestions"}
            </Button>
            {versionId && (
              <Button
                variant="outline"
                onClick={() =>
                  apiDownload(`/resumes/versions/${versionId}/export-pdf`, "optimized_resume.pdf")
                }
              >
                <Download className="h-4 w-4" />
                Export Optimized PDF
              </Button>
            )}
          </div>
        </div>

        {suggestions.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-slate-500">
              Click &ldquo;Generate Suggestions&rdquo; to receive non-fabricating AI &amp; rule-based improvements.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {suggestions.map((s) => (
              <Card key={s.id}>
                <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge variant="indigo" className="capitalize">{s.category.replace("_", " ")}</Badge>
                    <CardTitle>{s.section_name}</CardTitle>
                    <Badge variant="outline">{s.source}</Badge>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      variant={
                        s.status === "accepted"
                          ? "success"
                          : s.status === "rejected"
                          ? "danger"
                          : "default"
                      }
                      className="capitalize"
                    >
                      {s.status}
                    </Badge>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleDecision(s.id, "accepted")}
                    >
                      <Check className="h-3.5 w-3.5 text-emerald-600" />
                      Accept
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => handleDecision(s.id, "rejected")}
                    >
                      <X className="h-3.5 w-3.5 text-rose-600" />
                      Reject
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                      <p className="text-xs font-semibold uppercase text-slate-500 mb-1.5">Original</p>
                      <p className="text-sm text-slate-700 whitespace-pre-wrap">{s.original_text}</p>
                    </div>
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-4">
                      <p className="text-xs font-semibold uppercase text-emerald-700 mb-1.5">Suggested</p>
                      <p className="text-sm text-slate-900 whitespace-pre-wrap">{s.suggested_text}</p>
                    </div>
                  </div>
                  <CardDescription>{s.rationale}</CardDescription>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </DashboardShell>
  );
}
