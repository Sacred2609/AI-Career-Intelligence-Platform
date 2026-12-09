"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { apiFetch, getToken } from "@/lib/api";
import { ArrowLeft, FileCode2, Loader2, ShieldAlert } from "lucide-react";

interface FindingItem {
  id: string;
  finding_type: string;
  title: string;
  severity: string;
  description: string;
  supporting_file: string | null;
  recommendation: string;
}

interface AnalysisReport {
  id: string;
  files_inspected: string[];
  technologies_detected: string[];
  readme_score: number;
  structure_score: number;
  tests_detected: boolean;
  analysis_summary: string;
  findings: FindingItem[];
}

export default function RepositoryAnalysisReportPage() {
  const params = useParams<{ analysis_id: string }>();
  const router = useRouter();
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    apiFetch<AnalysisReport>(`/github/analysis/${params.analysis_id}`)
      .then(setReport)
      .finally(() => setLoading(false));
  }, [params.analysis_id, router]);

  if (loading || !report) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Loader2 className="h-6 w-6 animate-spin text-indigo-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <button
            onClick={() => router.push("/dashboard/projects/github")}
            className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
          >
            <ArrowLeft className="h-4 w-4" />
            GitHub Dashboard
          </button>
          <span className="text-xs font-semibold text-slate-500">Static Repository Inspection</span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h1 className="text-xl font-bold">Repository Analysis Report</h1>
          <p className="mt-2 text-sm text-slate-600">{report.analysis_summary}</p>
          <div className="mt-4 grid grid-cols-3 gap-4">
            <div className="rounded-xl bg-indigo-50 p-4">
              <div className="text-xs text-indigo-700">README Quality</div>
              <div className="text-2xl font-bold text-indigo-900">{report.readme_score}/100</div>
            </div>
            <div className="rounded-xl bg-emerald-50 p-4">
              <div className="text-xs text-emerald-700">Structure Score</div>
              <div className="text-2xl font-bold text-emerald-900">{report.structure_score}/100</div>
            </div>
            <div className="rounded-xl bg-slate-100 p-4">
              <div className="text-xs text-slate-600">Files Inspected</div>
              <div className="text-2xl font-bold text-slate-900">{report.files_inspected.length}</div>
            </div>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="flex items-center gap-2 text-lg font-bold">
            <ShieldAlert className="h-5 w-5 text-amber-600" />
            Findings & Recommendations
          </h2>
          <div className="mt-4 space-y-3">
            {report.findings.map((f) => (
              <div key={f.id} className="rounded-xl border border-slate-200 p-4 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900">{f.title}</span>
                  <span className="rounded-full bg-amber-100 px-2.5 py-0.5 font-semibold text-amber-800">
                    {f.severity}
                  </span>
                </div>
                <p className="mt-1 text-slate-600">{f.description}</p>
                {f.supporting_file && (
                  <p className="mt-1 flex items-center gap-1 text-slate-500">
                    <FileCode2 className="h-3.5 w-3.5" /> {f.supporting_file}
                  </p>
                )}
                <p className="mt-2 rounded-lg bg-slate-50 p-2 text-slate-800">
                  <span className="font-semibold">Recommendation:</span> {f.recommendation}
                </p>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
