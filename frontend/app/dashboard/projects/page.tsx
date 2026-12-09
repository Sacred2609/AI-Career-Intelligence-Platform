"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getToken } from "@/lib/api";
import {
  ArrowLeft,
  Compass,
  FolderGit2,
  GitBranch,
  Loader2,
  Plus,
  Trash2,
  X,
} from "lucide-react";

interface ProjectItem {
  id: string;
  title: string;
  description: string | null;
  technologies: string[];
  project_url: string | null;
  github_url: string | null;
  completion_status: string;
}

export default function ProjectsPortfolioPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [technologies, setTechnologies] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [statusVal, setStatusVal] = useState("Planned");

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadProjects();
  }, [router]);

  async function loadProjects() {
    setLoading(true);
    try {
      const data = await apiFetch<ProjectItem[]>("/projects");
      setProjects(data ?? []);
    } catch (err: any) {
      setError(err.message || "Failed to load projects");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    try {
      await apiFetch("/projects", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          technologies: technologies.split(",").map((s) => s.trim()).filter(Boolean),
          github_url: githubUrl || null,
          completion_status: statusVal,
        }),
      });
      setShowAdd(false);
      setTitle("");
      setDescription("");
      setTechnologies("");
      setGithubUrl("");
      loadProjects();
    } catch (err: any) {
      setError(err.message || "Failed to create project");
    }
  }

  async function handleDelete(id: string) {
    try {
      await apiFetch(`/projects/${id}`, { method: "DELETE" });
      loadProjects();
    } catch (err: any) {
      setError(err.message || "Failed to delete project");
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/dashboard")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </button>
            <div>
              <h1 className="flex items-center gap-2 text-xl font-bold">
                <FolderGit2 className="h-5 w-5 text-blue-600" />
                Project Intelligence Engine
              </h1>
              <p className="text-xs text-slate-500">Phase 5 (M8) • Portfolio, Discovery & GitHub Analysis</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => router.push("/dashboard/projects/discover")}
              className="flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-sm font-medium text-indigo-700 hover:bg-indigo-100"
            >
              <Compass className="h-4 w-4" />
              Discover Projects
            </button>
            <button
              onClick={() => router.push("/dashboard/projects/github")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <GitBranch className="h-4 w-4" />
              GitHub Intelligence
            </button>
            <button
              onClick={() => setShowAdd(true)}
              className="flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-blue-700"
            >
              <Plus className="h-4 w-4" />
              Add Project
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-500">
            <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading portfolio...
          </div>
        ) : projects.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
            <h2 className="text-lg font-bold">No Projects Yet</h2>
            <p className="mt-1 text-sm text-slate-600">
              Discover career-aligned project ideas or add an existing project to generate milestones and evidence.
            </p>
            <div className="mt-5 flex justify-center gap-3">
              <button
                onClick={() => router.push("/dashboard/projects/discover")}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
              >
                Discover Recommended Projects
              </button>
            </div>
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => (
              <div
                key={p.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-300"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
                      {p.completion_status}
                    </span>
                    <button
                      onClick={() => handleDelete(p.id)}
                      className="text-slate-400 hover:text-red-600"
                      title="Delete project"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                  <h3 className="mt-3 text-lg font-bold text-slate-900">{p.title}</h3>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-600">{p.description}</p>
                  <div className="mt-3 flex flex-wrap gap-1">
                    {(p.technologies ?? []).map((t) => (
                      <span
                        key={t}
                        className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>

                <button
                  onClick={() => router.push(`/dashboard/projects/${p.id}`)}
                  className="mt-5 w-full rounded-lg border border-slate-200 bg-slate-50 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-100"
                >
                  Open Project & Planner →
                </button>
              </div>
            ))}
          </div>
        )}
      </main>

      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold">Add Project</h3>
              <button onClick={() => setShowAdd(false)}>
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="mt-4 space-y-3 text-sm">
              <input
                required
                placeholder="Project Title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
              <textarea
                placeholder="Description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
              <input
                placeholder="Technologies (comma-separated, e.g. Python, FastAPI)"
                value={technologies}
                onChange={(e) => setTechnologies(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
              <input
                placeholder="GitHub URL (optional)"
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
              <select
                value={statusVal}
                onChange={(e) => setStatusVal(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="Planned">Planned</option>
                <option value="In Progress">In Progress</option>
                <option value="Completed">Completed</option>
              </select>
              <button
                type="submit"
                className="w-full rounded-lg bg-blue-600 py-2.5 font-semibold text-white hover:bg-blue-700"
              >
                Create Project
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
