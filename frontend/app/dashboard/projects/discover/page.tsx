"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getToken } from "@/lib/api";
import { ArrowLeft, Compass, Loader2, Sparkles } from "lucide-react";

interface RecommendedProject {
  project_template_id: string;
  title: string;
  category: string;
  difficulty: string;
  description: string;
  problem_statement: string;
  technology_stack: string[];
  estimated_duration_weeks: number;
  matching_score: number;
  matching_explanation: string;
  associated_skill_gaps: string[];
}

export default function DiscoverProjectsPage() {
  const router = useRouter();
  const [items, setItems] = useState<RecommendedProject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [startingId, setStartingId] = useState<string | null>(null);
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadRecommendations();
  }, [category, difficulty, router]);

  async function loadRecommendations() {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (category) params.set("category", category);
      if (difficulty) params.set("difficulty", difficulty);
      const q = params.toString() ? `?${params.toString()}` : "";
      const data = await apiFetch<RecommendedProject[]>(`/projects/recommendations${q}`);
      setItems(Array.isArray(data) ? data : []);
    } catch (err: any) {
      setError(err?.message || "Failed to load project recommendations.");
      setItems([]);
    } finally {
      setLoading(false);
    }
  }

  async function handleStartProject(rec: RecommendedProject) {
    setStartingId(rec.project_template_id);
    setError(null);
    try {
      const created = await apiFetch<{ id: string }>("/projects", {
        method: "POST",
        body: JSON.stringify({
          title: rec.title,
          description: rec.description,
          technologies: rec.technology_stack ?? [],
          completion_status: "In Progress",
        }),
      });
      await apiFetch(`/projects/${created.id}/generate-plan`, { method: "POST" });
      router.push(`/dashboard/projects/${created.id}`);
    } catch (err: any) {
      setError(err?.message || "Failed to start project.");
    } finally {
      setStartingId(null);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/dashboard/projects")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" />
              Portfolio
            </button>
            <h1 className="flex items-center gap-2 text-xl font-bold">
              <Compass className="h-5 w-5 text-indigo-600" />
              Discover Career-Aligned Projects
            </h1>
          </div>

          <div className="flex gap-2">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Categories</option>
              <option value="Artificial Intelligence">Artificial Intelligence</option>
              <option value="Machine Learning">Machine Learning</option>
              <option value="Backend Development">Backend Development</option>
              <option value="Full Stack Development">Full Stack Development</option>
              <option value="DevOps">DevOps</option>
            </select>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Difficulties</option>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        {error && (
          <div className="flex items-center justify-between rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            <span>{error}</span>
            <button
              onClick={loadRecommendations}
              className="rounded-lg bg-red-100 px-3 py-1 text-xs font-semibold text-red-800 hover:bg-red-200"
            >
              Retry
            </button>
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-500">
            <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Matching projects to your profile...
          </div>
        ) : !error && (items ?? []).length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">No Matching Projects Found</h2>
            <p className="mt-1 text-sm text-slate-600">
              Try clearing your category or difficulty filters to see all career-aligned project recommendations.
            </p>
          </div>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {items.map((rec) => (
              <div
                key={rec.project_template_id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
              >
                <div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 font-semibold text-indigo-700">
                      {rec.category} • {rec.difficulty}
                    </span>
                    <span className="font-bold text-emerald-600">{rec.matching_score}% Match</span>
                  </div>
                  <h2 className="mt-3 text-lg font-bold">{rec.title}</h2>
                  <p className="mt-1 text-xs text-slate-600">{rec.description}</p>
                  <p className="mt-3 rounded-lg bg-emerald-50 p-2.5 text-xs text-emerald-800">
                    {rec.matching_explanation}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-1">
                    {(rec.technology_stack ?? []).map((t) => (
                      <span
                        key={t}
                        className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>

                <button
                  onClick={() => handleStartProject(rec)}
                  disabled={startingId === rec.project_template_id}
                  className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  {startingId === rec.project_template_id ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Sparkles className="h-4 w-4" />
                  )}
                  Start Project & Generate Plan
                </button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
