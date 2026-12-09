"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getToken } from "@/lib/api";
import { ArrowLeft, GitBranch, Loader2, Play, Star, Unlink } from "lucide-react";

interface GitHubStatus {
  connected: boolean;
  github_username: string | null;
  granted_scopes?: string;
}

interface RepoItem {
  id: string;
  repository_name: string;
  full_name: string;
  description: string | null;
  primary_language: string | null;
  stars_count: number;
  visibility: string;
}

export default function GitHubDashboardPage() {
  const router = useRouter();
  const [status, setStatus] = useState<GitHubStatus>({ connected: false, github_username: null });
  const [repos, setRepos] = useState<RepoItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadGitHub();
  }, [router]);

  async function loadGitHub() {
    setLoading(true);
    try {
      const [st, rp] = await Promise.all([
        apiFetch<GitHubStatus>("/github/status"),
        apiFetch<RepoItem[]>("/github/repositories").catch(() => []),
      ]);
      setStatus(st);
      setRepos(rp ?? []);
    } finally {
      setLoading(false);
    }
  }

  async function handleConnect(includePrivate = false) {
    const res = await apiFetch<{ authorize_url: string }>(
      `/github/connect?include_private=${includePrivate}`
    );
    window.location.href = res.authorize_url;
  }

  async function handleDisconnect() {
    await apiFetch("/github/disconnect", { method: "DELETE" });
    loadGitHub();
  }

  async function handleAnalyze(repoId: string) {
    setAnalyzingId(repoId);
    setError(null);
    try {
      const res = await apiFetch<{ id: string }>(`/github/repositories/${repoId}/analyze`, {
        method: "POST",
      });
      router.push(`/dashboard/projects/github/analysis/${res.id}`);
    } catch (err: any) {
      setError(err.message || "Analysis failed");
    } finally {
      setAnalyzingId(null);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/dashboard/projects")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" />
              Portfolio
            </button>
            <h1 className="flex items-center gap-2 text-xl font-bold">
              <GitBranch className="h-5 w-5 text-slate-800" />
              GitHub Repository Intelligence
            </h1>
          </div>

          {status.connected && (
            <button
              onClick={handleDisconnect}
              className="flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100"
            >
              <Unlink className="h-3.5 w-3.5" />
              Disconnect ({status.github_username})
            </button>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-500">
            <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading GitHub status...
          </div>
        ) : !status.connected ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
            <h2 className="text-lg font-bold">Connect Your GitHub Account</h2>
            <p className="mt-1 text-sm text-slate-600">
              Authorize read-only access to inspect repository structure, README quality, and coding patterns.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-3">
              <button
                onClick={() => handleConnect(false)}
                className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800"
              >
                Connect Public Repositories
              </button>
              <button
                onClick={() => handleConnect(true)}
                className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
              >
                Connect Including Private Repos
              </button>
            </div>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {repos.map((r) => (
              <div key={r.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-slate-900">{r.repository_name}</h3>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium">
                    {r.visibility}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-600">{r.description || "No description"}</p>
                <div className="mt-3 flex items-center gap-4 text-xs text-slate-500">
                  {r.primary_language && <span>{r.primary_language}</span>}
                  <span className="flex items-center gap-1">
                    <Star className="h-3.5 w-3.5" /> {r.stars_count}
                  </span>
                </div>
                <button
                  onClick={() => handleAnalyze(r.id)}
                  disabled={analyzingId === r.id}
                  className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  {analyzingId === r.id ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Play className="h-3.5 w-3.5" />
                  )}
                  Run Static Repository Analysis
                </button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
