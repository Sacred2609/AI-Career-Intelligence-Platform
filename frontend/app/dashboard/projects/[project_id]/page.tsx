"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { apiFetch, getToken } from "@/lib/api";
import {
  ArrowLeft,
  CheckCircle2,
  Circle,
  Loader2,
  MessageSquare,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

interface ProjectDetail {
  id: string;
  title: string;
  description: string | null;
  technologies: string[];
  github_url: string | null;
  completion_status: string;
}

interface MilestoneItem {
  id: string;
  order_index: number;
  title: string;
  description: string;
  estimated_duration_days: number;
  expected_deliverables: string;
  is_completed: boolean;
}

interface ProjectPlanData {
  id: string;
  progress: number;
  milestones: MilestoneItem[];
}

export default function ProjectDetailPage() {
  const params = useParams<{ project_id: string }>();
  const router = useRouter();
  const projectId = params.project_id;

  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [plan, setPlan] = useState<ProjectPlanData | null>(null);
  const [loading, setLoading] = useState(true);

  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);

  const [skillName, setSkillName] = useState("");
  const [evDesc, setEvDesc] = useState("");
  const [evMsg, setEvMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadData();
  }, [projectId, router]);

  async function loadData() {
    setLoading(true);
    try {
      const p = await apiFetch<ProjectDetail>(`/projects/${projectId}`);
      setProject(p);
      try {
        const pl = await apiFetch<ProjectPlanData>(`/projects/${projectId}/plan`);
        setPlan(pl);
      } catch {
        setPlan(null);
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleGeneratePlan() {
    const pl = await apiFetch<ProjectPlanData>(`/projects/${projectId}/generate-plan`, {
      method: "POST",
    });
    setPlan(pl);
  }

  async function toggleMilestone(ms: MilestoneItem) {
    await apiFetch(`/projects/milestones/${ms.id}/progress`, {
      method: "PUT",
      body: JSON.stringify({ is_completed: !ms.is_completed }),
    });
    loadData();
  }

  async function handleAskAssistant(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    try {
      const res = await apiFetch<{ answer: string }>(`/projects/${projectId}/assistant`, {
        method: "POST",
        body: JSON.stringify({ question }),
      });
      setAnswer(res.answer);
    } finally {
      setAsking(false);
    }
  }

  async function handleAddEvidence(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch(`/projects/${projectId}/evidence`, {
      method: "POST",
      body: JSON.stringify({ skill_name: skillName, description: evDesc }),
    });
    setEvMsg(`Project-supported evidence added for ${skillName}!`);
    setSkillName("");
    setEvDesc("");
  }

  if (loading || !project) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <button
            onClick={() => router.push("/dashboard/projects")}
            className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
          >
            <ArrowLeft className="h-4 w-4" />
            Portfolio
          </button>
          <span className="rounded-full bg-blue-100 px-3 py-1 text-xs font-semibold text-blue-800">
            {project.completion_status}
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h1 className="text-2xl font-bold">{project.title}</h1>
          <p className="mt-2 text-sm text-slate-600">{project.description}</p>
          <div className="mt-4 flex flex-wrap gap-2">
            {(project.technologies ?? []).map((t) => (
              <span key={t} className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium">
                {t}
              </span>
            ))}
          </div>
        </section>

        {/* Development Plan */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold">Development Plan & Milestones</h2>
            {!plan ? (
              <button
                onClick={handleGeneratePlan}
                className="flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
              >
                <Sparkles className="h-4 w-4" /> Generate Plan
              </button>
            ) : (
              <span className="text-sm font-bold text-emerald-600">{plan.progress}% Complete</span>
            )}
          </div>

          {plan && (
            <div className="mt-4 space-y-3">
              {plan.milestones.map((ms) => (
                <div
                  key={ms.id}
                  onClick={() => toggleMilestone(ms)}
                  className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-4 hover:bg-slate-50"
                >
                  {ms.is_completed ? (
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
                  ) : (
                    <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-300" />
                  )}
                  <div>
                    <div className="font-bold text-slate-900">
                      Milestone {ms.order_index}: {ms.title}
                    </div>
                    <p className="text-xs text-slate-600">{ms.description}</p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Deliverable: {ms.expected_deliverables} • ~{ms.estimated_duration_days} days
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <div className="grid gap-6 md:grid-cols-2">
          {/* AI Assistant */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="flex items-center gap-2 font-bold">
              <MessageSquare className="h-4 w-4 text-indigo-600" />
              AI Project Improvement Assistant
            </h3>
            <form onSubmit={handleAskAssistant} className="mt-3 flex gap-2">
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="How can I improve my README or architecture?"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <button
                type="submit"
                disabled={asking}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white"
              >
                {asking ? "..." : "Ask"}
              </button>
            </form>
            {answer && (
              <div className="mt-3 whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-xs text-slate-700">
                {answer}
              </div>
            )}
          </section>

          {/* Project Evidence */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="flex items-center gap-2 font-bold">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              Add Project-Supported Evidence
            </h3>
            <form onSubmit={handleAddEvidence} className="mt-3 space-y-2.5 text-xs">
              <input
                required
                value={skillName}
                onChange={(e) => setSkillName(e.target.value)}
                placeholder="Skill demonstrated (e.g. FastAPI)"
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
              <textarea
                required
                value={evDesc}
                onChange={(e) => setEvDesc(e.target.value)}
                placeholder="Describe what you built to demonstrate this skill..."
                rows={2}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-emerald-600 py-2 font-semibold text-white hover:bg-emerald-700"
              >
                Save Project Evidence
              </button>
              {evMsg && <p className="text-emerald-700">{evMsg}</p>}
            </form>
          </section>
        </div>
      </main>
    </div>
  );
}
