"use client";

import { useState, type MouseEvent } from "react";
import { Calculator, Layers, ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";

type ScenarioKey = "minimum" | "expected" | "premium";

interface ScenarioSpec {
  key: ScenarioKey;
  label: string;
  tag: string;
  summary: string;
  effortFactor: string;
  qaAllowance: string;
  contingency: string;
  timelineRule: string;
  confidenceNote: string;
  bars: { label: string; pct: number }[];
}

const SCENARIOS: Record<ScenarioKey, ScenarioSpec> = {
  minimum: {
    key: "minimum",
    label: "Minimum",
    tag: "Lean Core Scope",
    summary: "Core MVP modules only; minimal integrations and baseline QA coverage.",
    effortFactor: "0.85× WBS baseline",
    qaAllowance: "12% QA & testing",
    contingency: "10% contingency",
    timelineRule: "Critical-path parallelized",
    confidenceNote: "Sourced DB rates where available; DEMO warning on gaps",
    bars: [
      { label: "Engineering (WBS × Rate)", pct: 68 },
      { label: "QA, PM & Deployment", pct: 20 },
      { label: "Infra, Licenses & Tax", pct: 12 },
    ],
  },
  expected: {
    key: "expected",
    label: "Expected",
    tag: "Fair Market Baseline",
    summary: "Full requested scope, standard security hardening, CI/CD, and documentation.",
    effortFactor: "1.00× WBS baseline",
    qaAllowance: "18% QA & testing",
    contingency: "15% contingency",
    timelineRule: "Balanced team concurrency",
    confidenceNote: "Driven by regional_rates + estimation_config multipliers",
    bars: [
      { label: "Engineering (WBS × Rate)", pct: 62 },
      { label: "QA, PM & Contingency", pct: 24 },
      { label: "Infra, Licenses & Tax", pct: 14 },
    ],
  },
  premium: {
    key: "premium",
    label: "Premium",
    tag: "Enterprise Hardened",
    summary: "High-availability architecture, security audit, extended SLA, and redundancy.",
    effortFactor: "1.25× WBS baseline",
    qaAllowance: "22% QA & security",
    contingency: "20% contingency",
    timelineRule: "Dedicated QA + SecOps track",
    confidenceNote: "Includes annual maintenance & compliance overhead",
    bars: [
      { label: "Engineering (WBS × Rate)", pct: 56 },
      { label: "QA, Security, PM & Risk", pct: 28 },
      { label: "HA Infra, Licenses & Tax", pct: 16 },
    ],
  },
};

export function HeroScenarioShowcase() {
  const [selected, setSelected] = useState<ScenarioKey>("expected");
  const [tilt, setTilt] = useState({ rotateX: 0, rotateY: 0 });
  const [imgFailed, setImgFailed] = useState(false);

  const active = SCENARIOS[selected];

  function handleMouseMove(e: MouseEvent<HTMLDivElement>) {
    if (typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return;
    }
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({
      rotateX: Number((-y * 7).toFixed(2)),
      rotateY: Number((x * 7).toFixed(2)),
    });
  }

  function handleMouseLeave() {
    setTilt({ rotateX: 0, rotateY: 0 });
  }

  return (
    <div className="relative min-w-0">
      {/* Ambient midnight glow behind the hero panel */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -inset-4 rounded-3xl bg-[radial-gradient(circle_at_top_right,rgba(56,189,248,0.16),transparent_55%),radial-gradient(circle_at_bottom_left,rgba(14,165,233,0.10),transparent_60%)] blur-xl"
      />

      <div
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        style={{
          transform: `perspective(1000px) rotateX(${tilt.rotateX}deg) rotateY(${tilt.rotateY}deg)`,
        }}
        className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-[#081124]/95 p-5 shadow-2xl shadow-black/50 transition-transform duration-200 ease-out motion-reduce:transform-none sm:p-6"
      >
        {/* Layered Hero Visual (costintel-hero-3d.png with safe architectural fallback) */}
        <div className="relative mb-5 overflow-hidden rounded-xl border border-slate-800 bg-[#040812]">
          {!imgFailed ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src="/images/costintel-hero-3d.png"
              alt="CostIntel AI deterministic architecture layers"
              onError={() => setImgFailed(true)}
              className="h-40 w-full object-cover opacity-85 sm:h-44"
            />
          ) : (
            <div className="relative flex h-40 w-full items-center justify-between overflow-hidden px-5 py-4 sm:h-44">
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_right,rgba(56,189,248,0.06)_1px,transparent_1px),linear-gradient(to_bottom,rgba(56,189,248,0.06)_1px,transparent_1px)] bg-[size:24px_24px]"
              />
              <div className="relative z-10 min-w-0 space-y-2">
                <span className="inline-flex items-center gap-1.5 rounded border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[11px] font-medium text-sky-300">
                  <Layers className="h-3 w-3 shrink-0" />
                  Bottom-Up Formula Stack
                </span>
                <p className="font-mono text-xs text-slate-300 sm:text-sm">
                  Σ(Role Hours × Regional Rate) + Infra + QA + PM + Contingency + Tax
                </p>
                <p className="text-xs text-slate-400">
                  Deterministic engine only — zero LLM-generated prices.
                </p>
              </div>
              <div
                aria-hidden="true"
                className="relative z-10 hidden h-24 w-24 shrink-0 items-center justify-center rounded-xl border border-sky-500/25 bg-[#081124] shadow-inner sm:flex"
              >
                <Calculator className="h-9 w-9 text-sky-400" />
              </div>
            </div>
          )}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 bg-[#060d1c] px-4 py-2 text-[11px] text-slate-400">
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-200">
              <ShieldCheck className="h-3.5 w-3.5 text-sky-400" />
              Engine Scenario Switcher
            </span>
            <span className="rounded border border-slate-700 bg-slate-900/90 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-slate-300">
              Formula Structure Preview
            </span>
          </div>
        </div>

        {/* Scenario Switcher Tabs */}
        <div
          role="tablist"
          aria-label="Cost scenario structure"
          className="grid grid-cols-3 gap-1.5 rounded-xl border border-slate-800 bg-[#040812] p-1"
        >
          {(["minimum", "expected", "premium"] as ScenarioKey[]).map((key) => {
            const isSelected = selected === key;
            return (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => setSelected(key)}
                className={cn(
                  "rounded-lg px-2.5 py-2 text-xs font-medium capitalize transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400 sm:text-sm",
                  isSelected
                    ? "bg-sky-500/20 text-sky-200 ring-1 ring-sky-400/40"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-200"
                )}
              >
                {SCENARIOS[key].label}
              </button>
            );
          })}
        </div>

        {/* Selected Scenario Details */}
        <div className="mt-4 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="min-w-0">
              <div className="text-sm font-semibold text-white">{active.tag}</div>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-400">{active.summary}</p>
            </div>
            <span className="shrink-0 rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 font-mono text-[11px] tabular-nums text-sky-300">
              {active.effortFactor}
            </span>
          </div>

          {/* Deterministic Component Share Bars */}
          <div className="space-y-2.5 rounded-xl border border-slate-800/90 bg-[#040812]/80 p-3.5">
            {active.bars.map((bar) => (
              <div key={bar.label} className="space-y-1">
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="truncate text-slate-300">{bar.label}</span>
                  <span className="shrink-0 font-mono tabular-nums text-slate-200">
                    {bar.pct}%
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-sky-400 transition-all duration-300"
                    style={{ width: `${bar.pct}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Config Multipliers */}
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="rounded-lg border border-slate-800 bg-[#040812]/70 px-3 py-2">
              <div className="text-[11px] text-slate-400">QA Allowance</div>
              <div className="mt-0.5 font-mono tabular-nums text-slate-200">
                {active.qaAllowance}
              </div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-[#040812]/70 px-3 py-2">
              <div className="text-[11px] text-slate-400">Risk Buffer</div>
              <div className="mt-0.5 font-mono tabular-nums text-slate-200">
                {active.contingency}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 pt-3 text-[11px] text-slate-400">
            <span>{active.timelineRule}</span>
            <span className="text-slate-300">{active.confidenceNote}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
