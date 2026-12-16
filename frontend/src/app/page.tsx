import Link from "next/link";
import {
  ArrowRight,
  Building2,
  Calculator,
  CheckCircle2,
  FileSpreadsheet,
  FileSearch,
  Globe2,
  Lock,
  MessageSquare,
  ShieldCheck,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-slate-900 text-white">
              <Calculator className="h-4 w-4" />
            </div>
            <span className="text-base font-semibold tracking-tight text-slate-900">
              CostIntel AI
            </span>
          </div>
          <nav className="hidden items-center gap-6 text-sm text-slate-600 md:flex">
            <a href="#methodology" className="hover:text-slate-900">
              Methodology
            </a>
            <a href="#capabilities" className="hover:text-slate-900">
              Capabilities
            </a>
            <a href="#governance" className="hover:text-slate-900">
              Governance
            </a>
          </nav>
          <div className="flex items-center gap-3">
            <Button variant="ghost" asChild>
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild>
              <Link href="/register">Create workspace</Link>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-16">
        <div className="max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 rounded-md border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700">
            <ShieldCheck className="h-3.5 w-3.5 text-slate-800" />
            Deterministic IT Project Cost Intelligence Platform
          </div>
          <h1 className="text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl">
            Know what your software or AI project should reasonably cost.
          </h1>
          <p className="text-lg leading-relaxed text-slate-600">
            CostIntel AI computes bottom-up engineering estimates from structured scope, regional
            developer compensation, infrastructure, QA, PM, and taxes—before you evaluate a single
            vendor quotation.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Button size="lg" asChild>
              <Link href="/register">
                Create organization workspace
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="/login">Sign in</Link>
            </Button>
          </div>
        </div>

        <section id="methodology" className="mt-16 space-y-6">
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-slate-950">
              Independent Three-Stage Costing Workflow
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Vendor quotes are never used to establish fair market cost. Every number is derived
              deterministically from work breakdown hours and sourced regional rate tables.
            </p>
          </div>
          <div className="grid gap-6 md:grid-cols-3">
            <Card className="border-slate-200 bg-white">
              <CardHeader>
                <div className="mb-2 flex h-8 w-8 items-center justify-center rounded-md bg-slate-100 text-slate-900">
                  <MessageSquare className="h-4 w-4" />
                </div>
                <CardTitle className="text-base">1. Structured Scope & WBS</CardTitle>
                <CardDescription>
                  Convert natural-language requirements into modules, integrations, roles, and
                  editable WBS tasks.
                </CardDescription>
              </CardHeader>
              <CardContent className="text-sm text-slate-600">
                Supports Software, AI/RAG/Agents, Data Engineering, Cloud/DevOps, and Security.
              </CardContent>
            </Card>

            <Card className="border-slate-200 bg-white">
              <CardHeader>
                <div className="mb-2 flex h-8 w-8 items-center justify-center rounded-md bg-slate-100 text-slate-900">
                  <Calculator className="h-4 w-4" />
                </div>
                <CardTitle className="text-base">2. Deterministic Cost Engine</CardTitle>
                <CardDescription>
                  Role hours multiplied by regional rates plus infra, licenses, QA, PM,
                  contingency, and taxes.
                </CardDescription>
              </CardHeader>
              <CardContent className="text-sm text-slate-600">
                Outputs Minimum, Expected, and Premium scenarios with explicit assumptions and
                confidence scoring.
              </CardContent>
            </Card>

            <Card className="border-slate-200 bg-white">
              <CardHeader>
                <div className="mb-2 flex h-8 w-8 items-center justify-center rounded-md bg-slate-100 text-slate-900">
                  <FileSearch className="h-4 w-4" />
                </div>
                <CardTitle className="text-base">3. Quotation & Vendor Audit</CardTitle>
                <CardDescription>
                  Upload PDF, DOCX, XLSX, or CSV quotes to benchmark against your independent
                  baseline.
                </CardDescription>
              </CardHeader>
              <CardContent className="text-sm text-slate-600">
                Flags missing testing, security gaps, hidden recurring fees, and timeline
                anomalies with evidence.
              </CardContent>
            </Card>
          </div>
        </section>

        <section id="capabilities" className="mt-16 grid gap-6 md:grid-cols-2">
          <Card className="border-slate-200 bg-white">
            <CardHeader>
              <Globe2 className="mb-2 h-5 w-5 text-slate-800" />
              <CardTitle>India-First & Global Rate Architecture</CardTitle>
              <CardDescription>
                City-level Indian compensation (Bengaluru, Mumbai, Delhi NCR, Hyderabad, Pune,
                Chennai, Indore, Ahmedabad, Jaipur, Kolkata) alongside US, UK, Europe, UAE, Canada,
                and Australia.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-600">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-slate-700" />
                <span>Separates employee salaries from freelancer, agency, and consulting rates</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-slate-700" />
                <span>Never mixes currencies without timestamped exchange rates</span>
              </div>
            </CardContent>
          </Card>

          <Card className="border-slate-200 bg-white">
            <CardHeader>
              <FileSpreadsheet className="mb-2 h-5 w-5 text-slate-800" />
              <CardTitle>Audit-Ready PDF & Excel Reports</CardTitle>
              <CardDescription>
                Export complete project intelligence reports containing requirements, WBS effort,
                team composition, 3-scenario budgets, quotation findings, and source citations.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-600">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-slate-700" />
                <span>Private organization-isolated report storage</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-slate-700" />
                <span>Explicit demo-rate warnings and confidence indicators</span>
              </div>
            </CardContent>
          </Card>
        </section>

        <section
          id="governance"
          className="mt-16 rounded-lg border border-slate-200 bg-white p-8"
        >
          <div className="grid gap-6 md:grid-cols-3">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Lock className="h-4 w-4" />
                Tenant Data Isolation
              </div>
              <p className="text-sm text-slate-600">
                Every project, estimate, quotation, chat conversation, and report is scoped
                strictly to your organization with role-based access control.
              </p>
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Building2 className="h-4 w-4" />
                Provenance-Tracked Companies
              </div>
              <p className="text-sm text-slate-600">
                Company profiles distinguish verified, self-reported, third-party, and unavailable
                fields without penalizing missing data.
              </p>
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <ShieldCheck className="h-4 w-4" />
                Zero LLM Price Fabrication
              </div>
              <p className="text-sm text-slate-600">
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
