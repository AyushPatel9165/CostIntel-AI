"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  FileSpreadsheet,
  FileText,
  Layers,
  LayoutGrid,
  Moon,
  Scale,
  ShieldAlert,
  Sparkles,
  Sun,
  Target,
  Users,
  Wallet,
} from "lucide-react";

type ThemeMode = "dark" | "light";

const WORKFLOW_STEPS = [
  {
    stepLabel: "STEP 01",
    title: "Define Project Scope",
    desc: "Break modules, roles, delivery timelines, and target region into a structured work breakdown.",
    icon: LayoutGrid,
  },
  {
    stepLabel: "STEP 02",
    title: "3-Scenario Modeling",
    desc: "Generate Minimum, Expected, and Premium cost ranges with separate currencies and clear rate basis.",
    icon: BarChart3,
  },
  {
    stepLabel: "STEP 03",
    title: "Upload Vendor Quote",
    desc: "Compare supplier proposals line-by-line against your independent baseline without guesswork.",
    icon: FileText,
  },
  {
    stepLabel: "STEP 04",
    title: "Evidence-Backed Audit",
    desc: "Surface missing QA/security items, recurring fee lock-ins, and neutral vendor clarification questions.",
    icon: Target,
  },
];

const ARCHITECTURE_PILLARS = [
  {
    title: "Deterministic WBS Engine",
    desc: "Separates engineering effort, QA, PM, infrastructure, licenses, and taxes so every cost driver is auditable.",
    icon: Layers,
  },
  {
    title: "Regional Rate Benchmarks",
    desc: "Distinguishes internal employee cost from agency billing rates across India, US, UK, EU, UAE, Canada, and Australia.",
    icon: Scale,
  },
  {
    title: "Provenance & Coverage",
    desc: "Flags Sourced, DEMO, and partial data explicitly—missing partner metrics remain unknown and are never fabricated.",
    icon: CheckCircle2,
  },
];

const CAPABILITIES = [
  {
    title: "Three-Scenario Costing",
    desc: "Evaluate Minimum, Expected, and Premium budgets side by side before committing capital.",
    icon: Sparkles,
  },
  {
    title: "Strict Currency Separation",
    desc: "Displays INR, USD, GBP, EUR, AED, CAD, and AUD cleanly without silent FX mixing.",
    icon: Wallet,
  },
  {
    title: "Missing Scope Detection",
    desc: "Identifies omitted testing, DevOps, or compliance line items in vendor proposals.",
    icon: ShieldAlert,
  },
  {
    title: "Employee vs. Agency Basis",
    desc: "Prevents apples-to-oranges comparisons between internal payroll and external agency quotes.",
    icon: Scale,
  },
  {
    title: "Partner Comparison",
    desc: "Compare delivery companies using verified coverage indicators and capability profiles.",
    icon: Users,
  },
  {
    title: "PDF & Excel Export",
    desc: "Generate executive-ready estimate and quotation audit reports for stakeholder signoff.",
    icon: FileSpreadsheet,
  },
];

export default function HomePage() {
  const [theme, setTheme] = useState<ThemeMode>("dark");
  const isDark = theme === "dark";

  return (
    <div
      className={`relative min-h-screen overflow-x-hidden transition-colors duration-300 ${
        isDark ? "text-slate-50" : "text-slate-900"
      }`}
    >
      {/* Fixed Cavern / Horizon Background */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#040914]"
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/costintel-cavern-bg.png"
          alt=""
          className={`h-full w-full object-cover object-center transition-all duration-500 ${
            isDark
              ? "scale-100 brightness-95 saturate-110"
              : "scale-105 brightness-110 contrast-105 saturate-100"
          }`}
        />

        {/* Theme-aware atmospheric scrim */}
        <div
          className={`absolute inset-0 transition-colors duration-500 ${
            isDark
              ? "bg-gradient-to-b from-[#040914]/65 via-[#040914]/45 to-[#040914]/85"
              : "bg-gradient-to-b from-white/40 via-sky-50/30 to-slate-100/50"
          }`}
        />
      </div>

      {/* Top Floating Pill Header */}
      <header className="sticky top-4 z-40 mx-auto max-w-6xl px-4 sm:px-6">
        <div
          className={`flex min-h-14 flex-wrap items-center justify-between gap-2 rounded-2xl border px-3.5 py-2 shadow-xl backdrop-blur-md transition-colors duration-300 ${
            isDark
              ? "border-slate-700/70 bg-[#0b1220]/80 shadow-black/40"
              : "border-slate-900/15 bg-white/85 shadow-slate-900/10"
          }`}
        >
          {/* Left: Logo + Title + Subtitle */}
          <Link href="/" className="flex min-w-0 items-center gap-2.5">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-sky-400 to-blue-600 text-xs font-extrabold text-white shadow-sm">
              CI
            </span>
            <div className="min-w-0">
              <div className="truncate text-sm font-bold leading-tight tracking-tight">
                CostIntel AI
              </div>
              <div
                className={`hidden truncate text-[10px] sm:block ${
                  isDark ? "text-slate-400" : "text-slate-600"
                }`}
              >
                Project Cost &amp; Quote Intelligence
              </div>
            </div>
          </Link>

          {/* Center: Nav Links + Sourced & DEMO Status Pill */}
          <nav
            aria-label="Primary navigation"
            className="hidden items-center gap-1.5 lg:flex"
          >
            <a
              href="#top"
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                isDark
                  ? "bg-slate-800/90 text-white"
                  : "bg-slate-900/10 text-slate-900"
              }`}
            >
              Home
            </a>
            <a
              href="#workflow"
              className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                isDark
                  ? "text-slate-300 hover:bg-slate-800/60 hover:text-white"
                  : "text-slate-700 hover:bg-slate-900/5 hover:text-slate-950"
              }`}
            >
              Workflow
            </a>
            <a
              href="#capabilities"
              className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                isDark
                  ? "text-slate-300 hover:bg-slate-800/60 hover:text-white"
                  : "text-slate-700 hover:bg-slate-900/5 hover:text-slate-950"
              }`}
            >
              Capabilities
            </a>
            <span
              className={`ml-1 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-bold ${
                isDark
                  ? "border-emerald-500/35 bg-emerald-500/15 text-emerald-300"
                  : "border-emerald-700/25 bg-emerald-500/15 text-emerald-800"
              }`}
            >
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Sourced &amp; DEMO
            </span>
          </nav>

          {/* Right: Dual Sun/Moon Toggle Pill + Sign in + Create workspace */}
          <div className="flex shrink-0 items-center gap-2">
            <div
              role="group"
              aria-label="Theme switcher"
              className={`inline-flex items-center rounded-full border p-0.5 ${
                isDark
                  ? "border-slate-700/80 bg-slate-900/90"
                  : "border-slate-900/15 bg-slate-100/90"
              }`}
            >
              <button
                type="button"
                onClick={() => setTheme("light")}
                aria-label="Light mode"
                title="Light mode"
                className={`flex h-6 w-6 items-center justify-center rounded-full transition ${
                  !isDark
                    ? "bg-white text-amber-500 shadow-xs"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Sun className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                aria-label="Dark mode"
                title="Dark mode"
                className={`flex h-6 w-6 items-center justify-center rounded-full transition ${
                  isDark
                    ? "bg-slate-700 text-sky-300 shadow-xs"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                <Moon className="h-3.5 w-3.5" />
              </button>
            </div>

            <Link
              href="/login"
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                isDark
                  ? "text-slate-200 hover:bg-slate-800/80 hover:text-white"
                  : "text-slate-800 hover:bg-slate-900/5"
              }`}
            >
              Sign in
            </Link>

            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-sky-400 to-blue-500 px-3.5 py-1.5 text-xs font-bold text-white shadow-md shadow-sky-500/25 transition hover:brightness-110"
            >
              Create workspace
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main id="top" className="relative z-10">
        {/* Hero Section */}
        <section className="mx-auto flex max-w-4xl flex-col items-center px-4 pb-10 pt-14 text-center sm:px-6 sm:pt-20">
          <div
            className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1 text-[10px] font-bold tracking-widest uppercase backdrop-blur-md ${
              isDark
                ? "border-slate-700/80 bg-slate-900/75 text-slate-200"
                : "border-slate-900/15 bg-white/85 text-slate-800"
            }`}
          >
            <Sparkles className="h-3 w-3 text-sky-400" />
            <span>DETERMINISTIC IT COST INTELLIGENCE</span>
          </div>

          <h1 className="mt-5 max-w-3xl text-3xl font-extrabold tracking-tight sm:text-5xl sm:leading-[1.1]">
            Know what your software or AI project should reasonably cost.
          </h1>

          <p
            className={`mt-4 max-w-2xl text-sm leading-relaxed sm:text-base ${
              isDark ? "text-slate-200/90" : "text-slate-700"
            }`}
          >
            Build independent Minimum, Expected, and Premium cost estimates before
            vendor bids arrive—keeping currencies separate and every Sourced or
            DEMO assumption transparent.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/register"
              className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-sky-400 to-blue-500 px-6 py-2.5 text-sm font-bold text-white shadow-lg shadow-sky-500/30 transition hover:brightness-110"
            >
              Create workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a
              href="#capabilities"
              className={`inline-flex items-center gap-2 rounded-full border px-6 py-2.5 text-sm font-semibold backdrop-blur-md transition ${
                isDark
                  ? "border-slate-600/80 bg-slate-900/70 text-slate-100 hover:border-sky-400/50 hover:bg-slate-800/80"
                  : "border-slate-900/15 bg-white/85 text-slate-900 hover:bg-white"
              }`}
            >
              Explore Features
              <ArrowRight className="h-4 w-4" />
            </a>
          </div>
        </section>

        <div className="mx-auto max-w-6xl space-y-12 px-4 pb-16 sm:px-6">
          {/* About CostIntel AI Frosted Glass Card */}
          <section
            className={`mx-auto max-w-2xl rounded-2xl border px-6 py-6 text-center shadow-xl backdrop-blur-md transition-colors duration-300 sm:px-8 ${
              isDark
                ? "border-slate-700/70 bg-[#0b1324]/80"
                : "border-slate-900/15 bg-white/90"
            }`}
          >
            <p
              className={`text-[10px] font-extrabold uppercase tracking-widest ${
                isDark ? "text-slate-400" : "text-slate-500"
              }`}
            >
              ABOUT COSTINTEL AI
            </p>
            <h2 className="mt-1.5 text-xl font-extrabold tracking-tight sm:text-2xl">
              Estimate Independently. Audit Every Quote.
            </h2>
            <p
              className={`mx-auto mt-2 max-w-xl text-xs leading-relaxed sm:text-sm ${
                isDark ? "text-slate-300" : "text-slate-700"
              }`}
            >
              CostIntel AI helps engineering leaders, founders, and procurement
              teams calculate defensible WBS budgets and uncover hidden gaps in
              vendor quotations.
            </p>
          </section>

          {/* Workflow Section (4 Cards) */}
          <section id="workflow" className="space-y-4">
            <div className="flex flex-wrap items-baseline gap-2">
              <span
                className={`text-xs font-extrabold uppercase tracking-widest ${
                  isDark ? "text-slate-300" : "text-slate-700"
                }`}
              >
                WORKFLOW
              </span>
              <span className={isDark ? "text-slate-500" : "text-slate-400"}>
                &mdash;
              </span>
              <h2 className="text-base font-bold tracking-tight sm:text-lg">
                From Scope to Verified Budget
              </h2>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {WORKFLOW_STEPS.map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.stepLabel}
                    className={`min-w-0 rounded-2xl border p-5 shadow-lg backdrop-blur-md transition-all duration-200 hover:-translate-y-1 ${
                      isDark
                        ? "border-slate-700/70 bg-[#0b1324]/80 hover:border-sky-400/50"
                        : "border-slate-900/15 bg-white/90 hover:border-sky-600/40"
                    }`}
                  >
                    <span
                      className={`mb-4 inline-flex h-9 w-9 items-center justify-center rounded-xl border ${
                        isDark
                          ? "border-sky-400/30 bg-sky-400/15 text-sky-300"
                          : "border-sky-700/20 bg-sky-600/10 text-sky-700"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                    </span>

                    <div className="text-xs font-bold sm:text-sm">
                      <span
                        className={`font-mono tabular-nums ${
                          isDark ? "text-slate-400" : "text-slate-500"
                        }`}
                      >
                        {item.stepLabel}
                      </span>{" "}
                      <span>&mdash; {item.title}</span>
                    </div>

                    <p
                      className={`mt-2 text-xs leading-relaxed ${
                        isDark ? "text-slate-300" : "text-slate-700"
                      }`}
                    >
                      {item.desc}
                    </p>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Architecture Section (3 Pillars) */}
          <section className="space-y-4">
            <div className="flex flex-wrap items-baseline gap-2">
              <span
                className={`text-xs font-extrabold uppercase tracking-widest ${
                  isDark ? "text-sky-400" : "text-sky-700"
                }`}
              >
                ARCHITECTURE
              </span>
              <span className={isDark ? "text-slate-500" : "text-slate-400"}>
                &mdash;
              </span>
              <h2 className="text-base font-bold tracking-tight sm:text-lg">
                Built on Transparent Cost Governance
              </h2>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              {ARCHITECTURE_PILLARS.map((pillar) => {
                const Icon = pillar.icon;
                return (
                  <div
                    key={pillar.title}
                    className={`min-w-0 rounded-2xl border p-5 shadow-lg backdrop-blur-md transition-all duration-200 hover:-translate-y-1 ${
                      isDark
                        ? "border-slate-700/70 bg-[#0b1324]/80 hover:border-sky-400/50"
                        : "border-slate-900/15 bg-white/90 hover:border-sky-600/40"
                    }`}
                  >
                    <span
                      className={`mb-3.5 inline-flex h-9 w-9 items-center justify-center rounded-xl border ${
                        isDark
                          ? "border-sky-400/30 bg-sky-400/15 text-sky-300"
                          : "border-sky-700/20 bg-sky-600/10 text-sky-700"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                    </span>
                    <h3 className="text-sm font-bold sm:text-base">
                      {pillar.title}
                    </h3>
                    <p
                      className={`mt-1.5 text-xs leading-relaxed sm:text-sm ${
                        isDark ? "text-slate-300" : "text-slate-700"
                      }`}
                    >
                      {pillar.desc}
                    </p>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Capabilities Section (6 Cards) */}
          <section id="capabilities" className="space-y-4">
            <div className="flex flex-wrap items-baseline gap-2">
              <span
                className={`text-xs font-extrabold uppercase tracking-widest ${
                  isDark ? "text-sky-400" : "text-sky-700"
                }`}
              >
                CAPABILITIES
              </span>
              <span className={isDark ? "text-slate-500" : "text-slate-400"}>
                &mdash;
              </span>
              <h2 className="text-base font-bold tracking-tight sm:text-lg">
                Everything You Need to Audit Smarter
              </h2>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {CAPABILITIES.map((cap) => {
                const Icon = cap.icon;
                return (
                  <div
                    key={cap.title}
                    className={`min-w-0 rounded-2xl border p-5 shadow-lg backdrop-blur-md transition-all duration-200 hover:-translate-y-1 ${
                      isDark
                        ? "border-slate-700/70 bg-[#0b1324]/80 hover:border-sky-400/50"
                        : "border-slate-900/15 bg-white/90 hover:border-sky-600/40"
                    }`}
                  >
                    <span
                      className={`mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl border ${
                        isDark
                          ? "border-sky-400/30 bg-sky-400/15 text-sky-300"
                          : "border-sky-700/20 bg-sky-600/10 text-sky-700"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                    </span>
                    <h3 className="text-sm font-bold sm:text-base">
                      {cap.title}
                    </h3>
                    <p
                      className={`mt-1.5 text-xs leading-relaxed ${
                        isDark ? "text-slate-300" : "text-slate-700"
                      }`}
                    >
                      {cap.desc}
                    </p>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Bottom CTA Banner */}
          <section
            className={`rounded-2xl border p-7 text-center shadow-xl backdrop-blur-md sm:p-9 ${
              isDark
                ? "border-slate-700/70 bg-[#0b1324]/80"
                : "border-slate-900/15 bg-white/90"
            }`}
          >
            <h2 className="text-xl font-extrabold tracking-tight sm:text-2xl">
              Ready to Benchmark Your Next Project?
            </h2>
            <p
              className={`mx-auto mt-2 max-w-xl text-xs leading-relaxed sm:text-sm ${
                isDark ? "text-slate-300" : "text-slate-700"
              }`}
            >
              Turn complex engineering scopes into clear, defensible budgets with
              CostIntel AI.
            </p>
            <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
              <Link
                href="/register"
                className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-sky-400 to-blue-500 px-6 py-2.5 text-sm font-bold text-white shadow-lg shadow-sky-500/25 transition hover:brightness-110"
              >
                Create workspace
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/login"
                className={`inline-flex items-center justify-center rounded-full border px-6 py-2.5 text-sm font-semibold backdrop-blur-md transition ${
                  isDark
                    ? "border-slate-600/80 bg-slate-900/75 text-slate-100 hover:bg-slate-800"
                    : "border-slate-900/15 bg-white/85 text-slate-900 hover:bg-white"
                }`}
              >
                Sign in
              </Link>
            </div>
          </section>
        </div>
      </main>

      {/* Footer */}
      <footer
        className={`relative z-10 border-t px-4 py-5 text-xs backdrop-blur-md sm:px-6 ${
          isDark
            ? "border-slate-800/80 bg-[#090f1c]/80 text-slate-400"
            : "border-slate-900/10 bg-white/85 text-slate-600"
        }`}
      >
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
          <div>
            <strong className={isDark ? "text-slate-100" : "text-slate-900"}>
              CostIntel AI
            </strong>{" "}
            &mdash; Deterministic IT Project Cost &amp; Quote Intelligence
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link href="/benchmarks" className="hover:underline">
              Benchmarks
            </Link>
            <span>&middot;</span>
            <Link href="/companies" className="hover:underline">
              Companies
            </Link>
            <span>&middot;</span>
            <Link href="/login" className="hover:underline">
              Sign in
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
