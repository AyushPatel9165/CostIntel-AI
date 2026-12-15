"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchProjectRisks, getStoredToken } from "@/lib/api";
import type { RiskFinding } from "@/types/quotation";

export default function ProjectRisksPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [risks, setRisks] = useState<RiskFinding[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }
    fetchProjectRisks(params.id)
      .then(setRisks)
      .finally(() => setLoading(false));
  }, [params.id, router]);

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-5xl space-y-6 px-6">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
          <h1 className="text-xl font-semibold text-slate-900">Project Risk Analysis</h1>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Quotation & Scope Risk Findings ({risks.length})</CardTitle>
            <CardDescription>
              Neutral, evidence-backed verification items across uploaded vendor quotations.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading ? (
              <p className="text-sm text-slate-500">Loading risks...</p>
            ) : risks.length === 0 ? (
              <p className="text-sm text-slate-500">
                No risk findings recorded yet. Upload and compare a vendor quotation first.
              </p>
            ) : (
              risks.map((r) => (
                <div key={r.id} className="rounded-md border p-4 text-sm">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 font-semibold">
                      <AlertTriangle className="h-4 w-4 text-amber-600" />
                      {r.title}
                    </div>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs uppercase">
                      {r.severity}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-700">{r.explanation}</p>
                  <p className="mt-2 text-xs text-slate-600">
                    <strong>Ask vendor:</strong> {r.suggested_question}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
