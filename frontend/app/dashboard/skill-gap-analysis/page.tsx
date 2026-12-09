"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  CheckCircle2,
  ExternalLink,
  GitCompare,
  Loader2,
  Play,
  Sparkles,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch, getToken } from "@/lib/api";

interface CareerRole {
  id: string;
  title: string;
  description: string;
  industry: string;
  review_status: string;
  required_skills_count: number;
}

interface RecommendationItem {
  id: string;
  recommendation: string;
  resource_title?: string | null;
  resource_url?: string | null;
  difficulty: string;
  expected_outcome: string;
  status: "Not Started" | "In Progress" | "Completed";
}

interface GapResultItem {
  id: string;
  skill_id: string;
  skill_name: string;
  category: string;
  description: string;
  classification: "DEMONSTRATED" | "DEVELOPING" | "MISSING" | "NOT_YET_ASSESSED";
  required_proficiency: string;
  supported_proficiency?: string | null;
  evidence_source?: string | null;
  importance: string;
  priority: string;
  explanation: string;
  priority_explanation: string;
  evidence_snapshot: string;
  recommendations: RecommendationItem[];
}

interface AnalysisData {
  id: string;
  career_role_id: string;
  role_title: string;
  rubric_version: string;
  analysis_date: string;
  total_required_skills: number;
  counts: Record<string, number>;
  results: GapResultItem[];
}

export default function SkillGapAnalysisPage() {
  const router = useRouter();
  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [selectedRoleId, setSelectedRoleId] = useState<string>("");
  const [analysis, setAnalysis] = useState<AnalysisData | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [filter, setFilter] = useState<string>("ALL");
  const [selectedSkill, setSelectedSkill] = useState<GapResultItem | null>(null);

  // Comparison state
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [comparisonMatrix, setComparisonMatrix] = useState<any[] | null>(null);
  const [comparing, setComparing] = useState(false);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const rList = await apiFetch<CareerRole[]>("/career-roles");
      setRoles(rList);
      if (rList.length > 0) setSelectedRoleId(rList[0].id);
      const latest = await apiFetch<AnalysisData>("/skill-gap/latest").catch(() => null);
      if (latest) {
        setAnalysis(latest);
        setSelectedRoleId(latest.career_role_id);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadInitial();
  }, [loadInitial, router]);

  async function handleRunAnalysis() {
    if (!selectedRoleId) return;
    setAnalyzing(true);
    try {
      const res = await apiFetch<AnalysisData>(`/skill-gap/analyze/${selectedRoleId}`, {
        method: "POST",
      });
      setAnalysis(res);
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleUpdateRecProgress(recId: string, status: string) {
    await apiFetch(`/skill-gap/recommendations/${recId}/progress`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
    if (analysis) {
      const refreshed = await apiFetch<AnalysisData>(`/skill-gap/${analysis.id}`);
      setAnalysis(refreshed);
    }
  }

  async function handleCompare() {
    if (compareIds.length < 2) return;
    setComparing(true);
    try {
      const res = await apiFetch<{ matrix: any[] }>("/skill-gap/compare", {
        method: "POST",
        body: JSON.stringify({ role_ids: compareIds }),
      });
      setComparisonMatrix(res.matrix);
    } finally {
      setComparing(false);
    }
  }

  const filteredResults = (analysis?.results || []).filter((r) => {
    if (filter === "ALL") return true;
    if (["DEMONSTRATED", "DEVELOPING", "MISSING", "NOT_YET_ASSESSED"].includes(filter)) {
      return r.classification === filter;
    }
    return r.priority === filter;
  });

  const chartData = analysis
    ? [
        { name: "Demonstrated", count: analysis.counts.DEMONSTRATED || 0, color: "#10b981" },
        { name: "Developing", count: analysis.counts.DEVELOPING || 0, color: "#f59e0b" },
        { name: "Missing", count: analysis.counts.MISSING || 0, color: "#ef4444" },
        { name: "Not Assessed", count: analysis.counts.NOT_YET_ASSESSED || 0, color: "#64748b" },
      ]
    : [];

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Loading Skill Gap Analyzer...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white px-4 py-4 sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
            >
              <ArrowLeft className="h-4 w-4" /> Dashboard
            </Link>
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-indigo-600" />
              <h1 className="text-lg font-bold text-slate-900">
                Intelligent Skill Gap Analyzer (M3)
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <select
              value={selectedRoleId}
              onChange={(e) => setSelectedRoleId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              {roles.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title} ({r.industry})
                </option>
              ))}
            </select>
            <button
              onClick={handleRunAnalysis}
              disabled={analyzing || !selectedRoleId}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Run Analysis
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 p-4 sm:p-6 lg:p-8">
        {!analysis ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">No Skill Gap Analysis Yet</h2>
            <p className="mt-2 text-sm text-slate-600">
              Select a target career role above and click <strong>Run Analysis</strong> to compare your Phase 1 profile and evidence against curated role requirements.
            </p>
          </div>
        ) : (
          <>
            {/* A. Overview */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium text-slate-500">Target Role</p>
                <p className="mt-1 text-base font-bold text-indigo-600">{analysis.role_title}</p>
                <p className="mt-1 text-[11px] text-slate-400">
                  {new Date(analysis.analysis_date).toLocaleDateString()} · {analysis.rubric_version}
                </p>
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium text-slate-500">Demonstrated</p>
                <p className="mt-1 text-2xl font-bold text-emerald-600">{analysis.counts.DEMONSTRATED || 0}</p>
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium text-slate-500">Developing</p>
                <p className="mt-1 text-2xl font-bold text-amber-600">{analysis.counts.DEVELOPING || 0}</p>
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium text-slate-500">Missing</p>
                <p className="mt-1 text-2xl font-bold text-red-600">{analysis.counts.MISSING || 0}</p>
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium text-slate-500">Not Yet Assessed</p>
                <p className="mt-1 text-2xl font-bold text-slate-600">{analysis.counts.NOT_YET_ASSESSED || 0}</p>
              </div>
            </div>

            {/* B. Skill Distribution */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900">Skill Evidence Distribution</h2>
              <div className="mt-4 h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                      {chartData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* C. Skill Gap Breakdown */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-base font-semibold text-slate-900">Skill Gap Breakdown</h2>
                <select
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                >
                  <option value="ALL">All Skills</option>
                  <option value="DEMONSTRATED">Demonstrated</option>
                  <option value="DEVELOPING">Developing</option>
                  <option value="MISSING">Missing</option>
                  <option value="NOT_YET_ASSESSED">Not Yet Assessed</option>
                  <option value="Critical Priority">Critical Priority</option>
                  <option value="High Priority">High Priority</option>
                  <option value="Medium Priority">Medium Priority</option>
                  <option value="Low Priority">Low Priority</option>
                </select>
              </div>

              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Skill</th>
                      <th className="px-4 py-3">Required</th>
                      <th className="px-4 py-3">Supported</th>
                      <th className="px-4 py-3">Evidence</th>
                      <th className="px-4 py-3">Classification</th>
                      <th className="px-4 py-3">Priority</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {filteredResults.map((r) => (
                      <tr
                        key={r.id}
                        onClick={() => setSelectedSkill(r)}
                        className="cursor-pointer hover:bg-slate-50"
                      >
                        <td className="px-4 py-3 font-medium text-indigo-600">{r.skill_name}</td>
                        <td className="px-4 py-3">{r.required_proficiency}</td>
                        <td className="px-4 py-3">{r.supported_proficiency || "—"}</td>
                        <td className="px-4 py-3 text-xs">{r.evidence_source || "None"}</td>
                        <td className="px-4 py-3">
                          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium">
                            {r.classification}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs font-semibold">{r.priority}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* E. Recommended Next Actions */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900">Recommended Next Actions</h2>
              <div className="mt-4 space-y-3">
                {analysis.results
                  .flatMap((r) => r.recommendations.map((rec) => ({ ...rec, skillName: r.skill_name, priority: r.priority })))
                  .map((rec) => (
                    <div key={rec.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 p-4 text-sm">
                      <div className="space-y-1">
                        <p className="font-semibold text-slate-900">
                          {rec.skillName} · <span className="text-xs text-indigo-600">{rec.priority}</span>
                        </p>
                        <p className="text-slate-600">{rec.recommendation}</p>
                        {rec.resource_url && (
                          <a href={rec.resource_url} target="_blank" className="inline-flex items-center gap-1 text-xs text-indigo-600 hover:underline">
                            {rec.resource_title || "Learning Resource"} <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                      <select
                        value={rec.status}
                        onChange={(e) => handleUpdateRecProgress(rec.id, e.target.value)}
                        className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
                      >
                        <option value="Not Started">Not Started</option>
                        <option value="In Progress">In Progress</option>
                        <option value="Completed">Completed</option>
                      </select>
                    </div>
                  ))}
              </div>
            </div>

            {/* F. Career Role Comparison */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <GitCompare className="h-5 w-5 text-indigo-600" />
                  <h2 className="text-base font-semibold text-slate-900">Compare Career Roles</h2>
                </div>
                <button
                  onClick={handleCompare}
                  disabled={compareIds.length < 2 || comparing}
                  className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white disabled:opacity-40"
                >
                  {comparing ? "Comparing..." : `Compare (${compareIds.length} selected)`}
                </button>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {roles.map((r) => {
                  const checked = compareIds.includes(r.id);
                  return (
                    <button
                      key={r.id}
                      onClick={() =>
                        setCompareIds((prev) =>
                          checked ? prev.filter((id) => id !== r.id) : [...prev, r.id]
                        )
                      }
                      className={`rounded-full border px-3 py-1 text-xs font-medium ${
                        checked
                          ? "border-indigo-600 bg-indigo-50 text-indigo-700"
                          : "border-slate-300 text-slate-600"
                      }`}
                    >
                      {checked && <CheckCircle2 className="mr-1 inline h-3 w-3" />}
                      {r.title}
                    </button>
                  );
                })}
              </div>
              {comparisonMatrix && (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b bg-slate-50">
                      <tr>
                        <th className="px-3 py-2">Skill</th>
                        {compareIds.map((id) => {
                          const role = roles.find((r) => r.id === id);
                          return <th key={id} className="px-3 py-2">{role?.title}</th>;
                        })}
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {comparisonMatrix.map((row) => (
                        <tr key={row.skill_name}>
                          <td className="px-3 py-2 font-medium">{row.skill_name}</td>
                          {compareIds.map((id) => {
                            const role = roles.find((r) => r.id === id);
                            const cell = role ? row.roles[role.title] : null;
                            return (
                              <td key={id} className="px-3 py-2">
                                {cell ? `${cell.expected_proficiency} (${cell.classification})` : "—"}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )}
      </main>

      {/* D. Skill Details Modal */}
      {selectedSkill && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between">
              <h3 className="text-lg font-bold text-slate-900">{selectedSkill.skill_name}</h3>
              <button onClick={() => setSelectedSkill(null)} className="text-slate-400 hover:text-slate-600">
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mt-2 text-sm text-slate-600">{selectedSkill.description}</p>
            <div className="mt-4 space-y-2 rounded-xl bg-slate-50 p-4 text-xs text-slate-700">
              <p><strong>Classification:</strong> {selectedSkill.classification} — {selectedSkill.explanation}</p>
              <p><strong>Priority:</strong> {selectedSkill.priority} — {selectedSkill.priority_explanation}</p>
              <p><strong>Evidence Snapshot:</strong> {selectedSkill.evidence_snapshot}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
