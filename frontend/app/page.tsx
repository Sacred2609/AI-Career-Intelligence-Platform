import Link from "next/link";
import {
  ArrowRight,
  Award,
  BookOpen,
  CheckCircle2,
  Database,
  FolderGit2,
  Layers,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900">
              AetherCareer
            </span>
            <span className="hidden rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 sm:inline-block">
              Phase 1: Student Profile
            </span>
          </div>
          <nav className="flex items-center gap-3">
            <Link
              href="/login"
              className="rounded-lg px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
            >
              Log in
            </Link>
            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-700"
            >
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-16 sm:px-6 lg:px-8 lg:pt-24">
        <div className="mx-auto max-w-3xl text-center">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3.5 py-1 text-xs font-semibold text-indigo-700">
            <ShieldCheck className="h-4 w-4" />
            Foundational Student Intelligence Profile (M1)
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
            Build your verified, structured{" "}
            <span className="text-indigo-600">career intelligence</span> profile.
          </h1>
          <p className="mt-6 text-lg leading-relaxed text-slate-600">
            AetherCareer organizes your academic background, technical skills,
            projects, certifications, and career goals into a single
            evidence-backed digital profile—ready for future AI career
            intelligence modules.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-4 sm:flex-row">
            <Link
              href="/register"
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-3.5 text-base font-semibold text-white shadow-sm transition hover:bg-indigo-700 sm:w-auto"
            >
              Create Your Profile
              <ArrowRight className="h-5 w-5" />
            </Link>
            <Link
              href="/login"
              className="inline-flex w-full items-center justify-center rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-base font-semibold text-slate-700 transition hover:bg-slate-50 sm:w-auto"
            >
              Sign in to Dashboard
            </Link>
          </div>
        </div>
      </section>

      {/* Key Benefits */}
      <section className="border-y border-slate-200 bg-slate-50 py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mb-12 text-center">
            <h2 className="text-2xl font-bold text-slate-900 sm:text-3xl">
              Built for evidence, clarity, and career readiness
            </h2>
            <p className="mt-2 text-slate-600">
              Every skill you add is tracked with its evidence source and
              timestamp—never conflating self-reported skills with verified
              assessments.
            </p>
          </div>
          <div className="grid gap-6 md:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <Database className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-semibold text-slate-900">
                Evidence-Backed Skill Store
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                Distinguishes between self-reported proficiency, project-backed
                work, and future independent assessments.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                <Layers className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-semibold text-slate-900">
                Structured Onboarding
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                A guided 7-step onboarding flow captures academics, skills,
                projects, certifications, and goals without overwhelming forms.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 text-amber-600">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-semibold text-slate-900">
                Privacy-First Architecture
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                Student-level data isolation, revocable integration consents,
                and full profile edit and deletion controls.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works & Feature Overview */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-2 lg:items-center">
          <div>
            <h2 className="text-2xl font-bold text-slate-900 sm:text-3xl">
              How Phase 1 works
            </h2>
            <p className="mt-3 text-slate-600">
              Phase 1 establishes your structured Student Intelligence Profile.
              Future modules—such as Skill Gap Analysis, Career Roadmaps, and
              Resume Intelligence—will build directly on this foundation.
            </p>
            <ul className="mt-6 space-y-4">
              {[
                "Register securely and complete the 7-step guided onboarding.",
                "Track skills with explicit evidence sources and timestamps.",
                "Showcase projects, tech stacks, certifications, and achievements.",
                "Monitor transparent, rule-based profile completion.",
              ].map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-indigo-600" />
                  <span className="text-sm text-slate-700">{item}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <BookOpen className="h-6 w-6 text-indigo-600" />
              <h4 className="mt-3 font-semibold text-slate-900">Academics</h4>
              <p className="mt-1 text-xs text-slate-600">
                Degree, branch, semester & graduation tracking.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <FolderGit2 className="h-6 w-6 text-indigo-600" />
              <h4 className="mt-3 font-semibold text-slate-900">Projects</h4>
              <p className="mt-1 text-xs text-slate-600">
                Tech stacks, GitHub links & completion status.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <Award className="h-6 w-6 text-indigo-600" />
              <h4 className="mt-3 font-semibold text-slate-900">Credentials</h4>
              <p className="mt-1 text-xs text-slate-600">
                Certifications & verified achievements.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <Sparkles className="h-6 w-6 text-indigo-600" />
              <h4 className="mt-3 font-semibold text-slate-900">Career Goals</h4>
              <p className="mt-1 text-xs text-slate-600">
                Target roles, domains & learning preferences.
              </p>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-slate-50 py-8 text-center text-xs text-slate-500">
        © {new Date().getFullYear()} AetherCareer — AI Career Intelligence
        Platform (Phase 1: Student Intelligence Profile).
      </footer>
    </div>
  );
}
