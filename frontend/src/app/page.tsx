import Link from "next/link";
import {
  ArrowRight,
  Building2,
  Calculator,
  CheckCircle2,
  FileSearch,
  FileSpreadsheet,
  Globe2,
  Lock,
  MessageSquare,
  ShieldCheck,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { HeroScenarioShowcase } from "@/components/landing/HeroScenarioShowcase";

const PILLARS = [
  {
    number: "01",
    title: "Structured Scope & WBS",
    description:
      "Convert natural-language requirements into modules, integrations, roles, and editable WBS tasks.",
    detail: "Supports Software, AI/RAG/Agents, Data Engineering, Cloud/DevOps, and Security.",
    icon: MessageSquare,
  },
  {
    number: "02",
    title: "Deterministic Cost Engine",
    description:
      "Role hours multiplied by regional rates plus infra, licenses, QA, PM, contingency, and taxes.",
    detail:
      "Outputs Minimum, Expected, and Premium scenarios with explicit assumptions and confidence scoring.",
    icon: Calculator,
  },
  {
    number: "03",
    title: "Quotation & Vendor Audit",
    description:
      "Upload PDF, DOCX, XLSX, or CSV quotes to benchmark against your independent baseline.",
    detail:
      "Flags missing testing, security gaps, hidden recurring fees, and timeline anomalies with evidence.",
    icon: FileSearch,
  },
];

export default function LandingPage() {
  return (
    <div className="relative min-h-screen overflow-x-hidden bg-[#040812] text-slate-100">
      {/* Subtle midnight-navy ambient glow */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-[520px] bg-[radial-gradient(ellipse_at_top,rgba(56,189,248,0.12),transparent_65%)]"
      />

      <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-[#040812]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-sky-500/30 bg-[#081124] text-sky-400">
              <Calculator className="h-4 w-4" />
            </div>
            <span className="truncate text-base font-semibold tracking-tight text-white">
              CostIntel AI
            </span>
          </div>

          <nav className="hidden items-center gap-6 text-sm text-slate-300 md:flex">
            <a href="#methodology" className="transition-colors hover:text-white">
              Methodology
            </a>
            <a href="#capabilities" className="transition-colors hover:text-white">
              Capabilities
            </a>
            <a href="#governance" className="transition-colors hover:text-white">
              Governance
            </a>
          </nav>

          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <Button
              variant="ghost"
              className="text-slate-200 hover:bg-slate-800/70 hover:text-white"
              asChild
            >
              <Link href="/login">Sign in</Link>
            </Button>
            <Button className="bg-sky-500 text-slate-950 hover:bg-sky-400" asChild>
              <Link href="/register">Create workspace</Link>
            </Button>
          </div>
        </div>
      </header>

      <main className="relative mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-16">
        <section className="grid items-center gap-10 lg:grid-cols-12">
          <div className="min-w-0 space-y-6 lg:col-span-6">
            <div className="inline-flex max-w-full items-center gap-2 rounded-md border border-slate-800 bg-[#081124] px-3 py-1 text-xs font-medium text-sky-300">
              <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-sky-400" />
              <span className="truncate">Deterministic IT Project Cost Intelligence Platform</span>
            </div>
            <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-5xl sm:leading-[1.12]">
              Know what your software or AI project should reasonably cost.
            </h1>
            <p className="text-base leading-relaxed text-slate-300 sm:text-lg">
              CostIntel AI computes bottom-up engineering estimates from structured scope, regional
              developer compensation, infrastructure, QA, PM, and taxes—before you evaluate a single
              vendor quotation.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Button size="lg" className="bg-sky-500 text-slate-950 hover:bg-sky-400" asChild>
                <Link href="/register">
                  Create organization workspace
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button
                size="lg"
                variant="outline"
                className="border-slate-700 bg-[#081124] text-slate-100 hover:bg-slate-800 hover:text-white"
                asChild
              >
                <Link href="/login">Sign in</Link>
              </Button>
            </div>
          </div>

          <div className="min-w-0 lg:col-span-6">
            <HeroScenarioShowcase />
          </div>
        </section>

        <section id="methodology" className="mt-20 space-y-6">
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-white sm:text-2xl">
              Independent Three-Stage Costing Workflow
            </h2>
            <p className="mt-1.5 max-w-3xl text-sm text-slate-400">
              Vendor quotes are never used to establish fair market cost. Every number is derived
              deterministically from work breakdown hours and sourced regional rate tables.
            </p>
          </div>
          <div className="grid gap-6 md:grid-cols-3">
            {PILLARS.map((pillar) => {
              const Icon = pillar.icon;
              return (
                <Card
                  key={pillar.number}
                  className="min-w-0 border-slate-800 bg-[#081124] text-slate-100 transition-transform duration-200 hover:-translate-y-1.5 hover:border-sky-500/40 motion-reduce:hover:translate-y-0"
                >
                  <CardHeader>
                    <div className="mb-3 flex items-center justify-between gap-3">
                      <div className="flex h-9 w-9 items-center justify-center rounded-md border border-slate-700 bg-[#040812] text-sky-400">
                        <Icon className="h-4 w-4" />
                      </div>
                      <span className="font-mono text-xs font-semibold tabular-nums text-sky-400">
                        {pillar.number}
                      </span>
                    </div>
                    <CardTitle className="text-base text-white">{pillar.title}</CardTitle>
                    <CardDescription className="text-slate-400">
                      {pillar.description}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="text-sm text-slate-300">{pillar.detail}</CardContent>
                </Card>
              );
            })}
          </div>
        </section>

        <section id="capabilities" className="mt-16 grid gap-6 md:grid-cols-2">
          <Card className="min-w-0 border-slate-800 bg-[#081124] text-slate-100">
            <CardHeader>
              <Globe2 className="mb-2 h-5 w-5 text-sky-400" />
              <CardTitle className="text-white">India-First & Global Rate Architecture</CardTitle>
              <CardDescription className="text-slate-400">
                City-level Indian compensation (Bengaluru, Mumbai, Delhi NCR, Hyderabad, Pune,
                Chennai, Indore, Ahmedabad, Jaipur, Kolkata) alongside US, UK, Europe, UAE, Canada,
                and Australia.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5 text-sm text-slate-300">
              <div className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                <span>Separates employee salaries from freelancer, agency, and consulting rates</span>
              </div>
              <div className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                <span>Never mixes currencies without timestamped exchange rates</span>
              </div>
            </CardContent>
          </Card>

          <Card className="min-w-0 border-slate-800 bg-[#081124] text-slate-100">
            <CardHeader>
              <FileSpreadsheet className="mb-2 h-5 w-5 text-sky-400" />
              <CardTitle className="text-white">Audit-Ready PDF & Excel Reports</CardTitle>
              <CardDescription className="text-slate-400">
                Export complete project intelligence reports containing requirements, WBS effort,
                team composition, 3-scenario budgets, quotation findings, and source citations.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5 text-sm text-slate-300">
              <div className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                <span>Private organization-isolated report storage</span>
              </div>
              <div className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                <span>Explicit demo-rate warnings and confidence indicators</span>
              </div>
            </CardContent>
          </Card>
        </section>

        <section
          id="governance"
          className="mt-16 rounded-xl border border-slate-800 bg-[#081124] p-6 sm:p-8"
        >
          <div className="grid gap-6 md:grid-cols-3">
            <div className="min-w-0 space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <Lock className="h-4 w-4 shrink-0 text-sky-400" />
                Tenant Data Isolation
              </div>
              <p className="text-sm text-slate-400">
                Every project, estimate, quotation, chat conversation, and report is scoped
                strictly to your organization with role-based access control.
              </p>
            </div>
            <div className="min-w-0 space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <Building2 className="h-4 w-4 shrink-0 text-sky-400" />
                Provenance-Tracked Companies
              </div>
              <p className="text-sm text-slate-400">
                Company profiles distinguish verified, self-reported, third-party, and unavailable
                fields without penalizing missing data.
              </p>
            </div>
            <div className="min-w-0 space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <ShieldCheck className="h-4 w-4 shrink-0 text-sky-400" />
                Zero LLM Price Fabrication
              </div>
              <p className="text-sm text-slate-400">
                The AI Project Cost Consultant queries deterministic tools and verified knowledge
                chunks, blocking ungrounded numerical claims.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
