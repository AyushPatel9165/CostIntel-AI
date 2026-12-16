"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  FileSpreadsheet,
  Layers,
  Moon,
  ShieldAlert,
  Sparkles,
  Sun,
} from "lucide-react";

type ThemeMode = "dark" | "light";

const WORKFLOW_STEPS = [
  {
    num: "01",
    stepLabel: "STEP 01",
    title: "Define Project Scope",
    desc: "Break modules, roles, delivery timelines, and target region into a structured work breakdown.",
    icon: Layers,
  },
  {
    num: "02",
    stepLabel: "STEP 02",
    title: "3-Scenario Modeling",
    desc: "Generate Minimum, Expected, and Premium cost ranges with separate currencies and clear rate basis.",
    icon: BarChart3,
  },
  {
    num: "03",
    stepLabel: "STEP 03",
    title: "Upload Vendor Quote",
    desc: "Compare supplier proposals line-by-line against your independent baseline without guesswork.",
    icon: FileSpreadsheet,
  },
  {
    num: "04",
    stepLabel: "STEP 04",
    title: "Evidence-Backed Audit",
    desc: "Surface missing QA/security items, recurring fee lock-ins, and neutral vendor clarification questions.",
    icon: ShieldAlert,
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
          src="/images/costintel-cavern-bg.jpg"
          alt=""
          className={`h-full w-full object-cover object-center transition-all duration-500 ${
            isDark
              ? "scale-100 brightness-90 saturate-110"
              : "scale-105 brightness-125 contrast-95 saturate-90"
          }`}
        />

        {/* Theme-aware atmospheric scrim */}
        <div
          className={`absolute inset-0 transition-colors duration-500 ${
            isDark
              ? "bg-gradient-to-b from-[#040914]/70 via-[#040914]/50 to-[#040914]/85"
              : "bg-gradient-to-b from-sky-50/70 via-white/50 to-slate-100/82"
          }`}
        />
      </div>

      {/* Top Glass Header */}
      <header className="sticky top-3 z-40 mx-auto max-w-6xl px-4 sm:px-6">
        <div
          className={`flex min-h-14 flex-wrap items-center justify-between gap-2 rounded-2xl border px-4 py-2 backdrop-blur-md transition-colors duration-300 ${
            isDark
              ? "border-slate-700/70 bg-[#090f1c]/75"
              : "border-slate-900/15 bg-white/80"
          }`}
        >
          <Link href="/" className="flex min-w-0 items-center gap-2.5">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-sky-400 to-blue-600 text-xs font-extrabold text-white shadow-sm">
              CI
            </span>
            <div className="min-w-0">
              <div className="truncate text-sm font-bold tracking-tight">
                CostIntel AI
              </div>
              <div
                className={`hidden truncate text-[11px] sm:block ${
                  isDark ? "text-slate-400" : "text-slate-600"
                }`}
              >
                Project Cost &amp; Quote Intelligence
              </div>
            </div>
          </Link>

          <nav
            aria-label="Landing navigation"
            className="hidden items-center gap-2 md:flex"
          >
            <a
              href="#top"
              className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                isDark
                  ? "border-slate-700/80 bg-slate-900/70 text-slate-200 hover:border-sky-400/50"
                  : "border-slate-900/15 bg-white/85 text-slate-800 hover:border-sky-600/40"
              }`}
            >
              Home
            </a>
            <a
              href="#workflow"
              className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                isDark
                  ? "border-slate-700/80 bg-slate-900/70 text-slate-200 hover:border-sky-400/50"
                  : "border-slate-900/15 bg-white/85 text-slate-800 hover:border-sky-600/40"
              }`}
            >
              Workflow
            </a>
            <Link
              href="/benchmarks"
              className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                isDark
                  ? "border-slate-700/80 bg-slate-900/70 text-slate-200 hover:border-sky-400/50"
                  : "border-slate-900/15 bg-white/85 text-slate-800 hover:border-sky-600/40"
              }`}
            >
              Benchmarks
            </Link>
          </nav>

          <div className="flex shrink-0 items-center gap-2">
            <span
              className={`hidden rounded-full border px-3 py-1 text-[11px] font-bold sm:inline-flex ${
                isDark
                  ? "border-emerald-500/35 bg-emerald-500/15 text-emerald-300"
                  : "border-emerald-700/25 bg-emerald-500/15 text-emerald-800"
              }`}
            >
              &bull; Sourced &amp; DEMO
            </span>

            <button
              type="button"
              onClick={() => setTheme(isDark ? "light" : "dark")}
              aria-label="Toggle dark or light mode"
              title={isDark ? "Switch to Light Mode" : "Switch to Dark Mode"}
              className={`flex h-8 w-8 items-center justify-center rounded-full border transition ${
                isDark
                  ? "border-slate-700/80 bg-slate-900/80 text-amber-300 hover:border-sky-400/50"
                  : "border-slate-900/15 bg-white/85 text-slate-800 hover:border-sky-600/40"
              }`}
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <Link
              href="/login"
              className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${
                isDark
                  ? "border-slate-700/80 bg-slate-900/80 text-slate-200 hover:bg-slate-800"
                  : "border-slate-900/15 bg-white/85 text-slate-800 hover:bg-white"
              }`}
            >
              Sign in
            </Link>

            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-sky-400 to-blue-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-sm transition hover:brightness-110"
            >
              Create workspace
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Main Content Layer */}
      <main id="top" className="relative z-10">
        {/* Hero */}
        <section className="mx-auto flex min-h-[68vh] max-w-4xl flex-col items-center justify-center px-4 py-14 text-center sm:px-6 sm:py-20">
          <div
            className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1 text-[11px] font-bold tracking-wider backdrop-blur-md ${
              isDark
                ? "border-slate-700/80 bg-slate-900/75 text-slate-200"
                : "border-slate-900/15 bg-white/85 text-slate-800"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5 text-sky-400" />
            <span>DETERMINISTIC IT COST INTELLIGENCE</span>
          </div>

          <h1 className="mt-5 text-3xl font-extrabold tracking-tight sm:text-5xl sm:leading-[1.08]">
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
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-sky-400 to-blue-600 px-5 py-2.5 text-sm font-bold text-white shadow-lg shadow-sky-500/25 transition hover:brightness-110"
            >
              Create workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/login"
              className={`inline-flex items-center justify-center rounded-xl border px-5 py-2.5 text-sm font-semibold backdrop-blur-md transition ${
                isDark
                  ? "border-slate-600/80 bg-slate-900/75 text-slate-100 hover:bg-slate-800"
                  : "border-slate-900/15 bg-white/85 text-slate-900 hover:bg-white"
              }`}
            >
              Sign in
            </Link>
          </div>
        </section>

        <div className="mx-auto max-w-6xl space-y-12 px-4 pb-16 sm:px-6">
          {/* About CostIntel AI Banner Card */}
          <section
            className={`mx-auto max-w-3xl rounded-2xl border p-6 text-center backdrop-blur-md transition-colors duration-300 sm:p-8 ${
              isDark
                ? "border-slate-700/70 bg-[#0b1324]/75"
                : "border-slate-900/12 bg-white/80"
            }`}
          >
            <p
              className={`text-[11px] font-extrabold uppercase tracking-widest ${
                isDark ? "text-sky-400" : "text-sky-700"
              }`}
            >
              ABOUT COSTINTEL AI
            </p>
            <h2 className="mt-1.5 text-2xl font-extrabold tracking-tight sm:text-3xl">
              Estimate Independently. Audit Every Quote.
            </h2>
            <p
              className={`mx-auto mt-2.5 max-w-2xl text-sm leading-relaxed ${
                isDark ? "text-slate-300" : "text-slate-700"
              }`}
            >
              CostIntel AI helps engineering leaders, founders, and procurement
              teams calculate defensible WBS budgets and uncover hidden gaps in
              vendor quotations.
            </p>
          </section>

          {/* Workflow Section */}
          <section id="workflow" className="space-y-5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <div className="flex flex-wrap items-baseline gap-2.5">
                <span
                  className={`text-xs font-extrabold uppercase tracking-widest ${
                    isDark ? "text-sky-400" : "text-sky-700"
                  }`}
                >
                  WORKFLOW
                </span>
                <span className={isDark ? "text-slate-500" : "text-slate-400"}>
                  &mdash;
                </span>
                <h2 className="text-xl font-extrabold tracking-tight sm:text-2xl">
                  From Scope to Verified Budget
                </h2>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {WORKFLOW_STEPS.map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.num}
                    className={`min-w-0 rounded-2xl border p-5 backdrop-blur-md transition-all duration-200 hover:-translate-y-1 ${
                      isDark
                        ? "border-slate-700/70 bg-[#0b1324]/78 hover:border-sky-400/50"
                        : "border-slate-900/12 bg-white/82 hover:border-sky-600/40"
                    }`}
                  >
                    <div className="mb-4 flex items-center justify-between gap-2">
                      <span
                        className={`flex h-9 w-9 items-center justify-center rounded-xl border ${
                          isDark
                            ? "border-sky-400/25 bg-sky-400/10 text-sky-300"
                            : "border-sky-700/20 bg-sky-600/10 text-sky-700"
                        }`}
                      >
                        <Icon className="h-4 w-4" />
                      </span>
                      <span
                        className={`font-mono text-[10px] font-bold tracking-wider tabular-nums ${
                          isDark ? "text-slate-400" : "text-slate-500"
                        }`}
                      >
                        {item.stepLabel}
                      </span>
                    </div>

                    <h3 className="text-sm font-bold sm:text-base">{item.title}</h3>
                    <p
                      className={`mt-1.5 text-xs leading-relaxed ${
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
        </div>
      </main>
    </div>
  );
}
