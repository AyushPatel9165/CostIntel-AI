import Link from "next/link";
import { ArrowRight, Calculator, FileSearch, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-slate-900 text-white">
              <Calculator className="h-4 w-4" />
            </div>
            <span className="text-base font-semibold tracking-tight text-slate-900">
              CostIntel AI
            </span>
          </div>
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
          <div className="inline-flex items-center rounded-md border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700">
            Deterministic IT Project Cost Intelligence
          </div>
          <h1 className="text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl">
            Know what your software or AI project should actually cost.
          </h1>
          <p className="text-lg leading-relaxed text-slate-600">
            CostIntel AI builds bottom-up engineering estimates from real scope, regional developer
            rates, infrastructure, and delivery overhead—before you evaluate vendor quotations.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Button size="lg" asChild>
              <Link href="/register">
                Get started
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="/login">Sign in to workspace</Link>
            </Button>
          </div>
        </div>

        <section className="mt-16 grid gap-6 md:grid-cols-3">
          <Card>
            <CardHeader>
              <Calculator className="mb-2 h-5 w-5 text-slate-800" />
              <CardTitle>Deterministic Cost Engine</CardTitle>
              <CardDescription>
                Bottom-up calculations from role hours, regional rates, infra, QA, PM, and taxes.
              </CardDescription>
            </CardHeader>
            <CardContent className="text-sm text-slate-600">
              Minimum, expected, and enterprise scenarios with transparent assumptions.
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <FileSearch className="mb-2 h-5 w-5 text-slate-800" />
              <CardTitle>Quotation Benchmarking</CardTitle>
              <CardDescription>
                Compare vendor proposals against your independent baseline estimate.
              </CardDescription>
            </CardHeader>
            <CardContent className="text-sm text-slate-600">
              Spot missing deliverables, hidden recurring charges, and timeline gaps.
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <ShieldCheck className="mb-2 h-5 w-5 text-slate-800" />
              <CardTitle>Organization Isolation</CardTitle>
              <CardDescription>
                Tenant-scoped workspaces with role-based access control and audit trails.
              </CardDescription>
            </CardHeader>
            <CardContent className="text-sm text-slate-600">
              Your project scopes and vendor quotations stay private to your organization.
            </CardContent>
          </Card>
        </section>
      </main>
    </div>
  );
}
