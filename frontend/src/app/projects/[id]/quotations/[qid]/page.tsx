"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft, Scale, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  compareQuotation,
  fetchProjectQuotations,
  fetchQuotation,
  getStoredToken,
  updateQuotation,
} from "@/lib/api";
import type { QuotationRecord } from "@/types/quotation";

export default function QuotationAnalysisPage() {
  const params = useParams<{ id: string; qid: string }>();
  const router = useRouter();
  const [quote, setQuote] = useState<QuotationRecord | null>(null);
  const [allQuotes, setAllQuotes] = useState<QuotationRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }
    Promise.all([fetchQuotation(params.qid), fetchProjectQuotations(params.id)])
      .then(([q, list]) => {
        setQuote(q);
        setAllQuotes(list);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load quotation"))
      .finally(() => setLoading(false));
  }, [params.id, params.qid, router]);

  async function handleSave() {
    if (!quote) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await updateQuotation(quote.id, {
        vendor_name: quote.vendor_name,
        quoted_amount: quote.quoted_amount,
        currency: quote.currency,
        scope_summary: quote.scope_summary,
        timeline_weeks: quote.timeline_weeks,
        maintenance_terms: quote.maintenance_terms,
        support_terms: quote.support_terms,
        payment_terms: quote.payment_terms,
      });
      setQuote(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleCompare() {
    if (!quote) return;
    setBusy(true);
    setError(null);
    try {
      const compared = await compareQuotation(quote.id);
      setQuote(compared);
      const list = await fetchProjectQuotations(params.id);
      setAllQuotes(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading quotation analysis...
      </div>
    );
  }

  if (!quote) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-slate-50">
        <p className="text-sm text-red-700">{error || "Quotation not found"}</p>
        <Button variant="outline" asChild>
          <Link href="/dashboard">Back to Dashboard</Link>
        </Button>
      </div>
    );
  }

  const cmp = quote.comparison_summary as Record<string, number | string | null> | null;

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-6xl space-y-6 px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/dashboard">
                <ArrowLeft className="h-4 w-4" />
                Dashboard
              </Link>
            </Button>
            <div>
              <h1 className="text-xl font-semibold text-slate-900">Quotation Analysis</h1>
              <p className="text-xs text-slate-500">
                Extractor: {quote.extraction_provider} · Status: {quote.status}
                {quote.ocr_status === "unavailable"
                  ? " · OCR unavailable (enter fields manually below)"
                  : ""}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={handleSave} disabled={busy}>
              <Save className="h-4 w-4" />
              Save Edits
            </Button>
            <Button size="sm" onClick={handleCompare} disabled={busy}>
              <Scale className="h-4 w-4" />
              Compare vs Independent Estimate
            </Button>
          </div>
        </div>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {cmp && (
          <div className="grid gap-4 md:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Vendor Quote</CardDescription>
                <CardTitle className="text-xl">
                  {cmp.estimate_currency} {Number(cmp.quoted_amount_normalized || 0).toLocaleString()}
                </CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Independent Minimum</CardDescription>
                <CardTitle className="text-xl">
                  {cmp.estimate_currency} {Number(cmp.minimum_estimate || 0).toLocaleString()}
                </CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Independent Expected</CardDescription>
                <CardTitle className="text-xl">
                  {cmp.estimate_currency} {Number(cmp.expected_estimate || 0).toLocaleString()}
                </CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Variance vs Expected</CardDescription>
                <CardTitle className="text-xl">
                  {cmp.variance_vs_expected_pct !== null ? `${cmp.variance_vs_expected_pct}%` : "N/A"}
                </CardTitle>
              </CardHeader>
            </Card>
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Extracted Quotation Fields (Editable)</CardTitle>
            <CardDescription>
              Unextracted fields remain &quot;not found&quot; rather than guessed. Edit any field before comparing.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-3">
            <div className="space-y-1.5">
              <Label>Vendor Name</Label>
              <Input
                value={quote.vendor_name}
                onChange={(e) => setQuote({ ...quote, vendor_name: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Quoted Amount</Label>
              <Input
                type="number"
                value={quote.quoted_amount ?? ""}
                onChange={(e) =>
                  setQuote({
                    ...quote,
                    quoted_amount: e.target.value ? Number(e.target.value) : null,
                  })
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Currency</Label>
              <Input
                value={quote.currency}
                onChange={(e) => setQuote({ ...quote, currency: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Timeline (Weeks)</Label>
              <Input
                type="number"
                value={quote.timeline_weeks ?? ""}
                onChange={(e) =>
                  setQuote({
                    ...quote,
                    timeline_weeks: e.target.value ? Number(e.target.value) : null,
                  })
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Maintenance Terms</Label>
              <Input
                value={quote.maintenance_terms}
                onChange={(e) => setQuote({ ...quote, maintenance_terms: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Support Terms</Label>
              <Input
                value={quote.support_terms}
                onChange={(e) => setQuote({ ...quote, support_terms: e.target.value })}
              />
            </div>
            <div className="space-y-1.5 md:col-span-3">
              <Label>Scope Summary</Label>
              <textarea
                rows={3}
                value={quote.scope_summary}
                onChange={(e) => setQuote({ ...quote, scope_summary: e.target.value })}
                className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Findings & Verification Items ({quote.findings.length})</CardTitle>
            <CardDescription>
              Evidence-backed observations comparing the vendor proposal against the independent estimate.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {quote.findings.length === 0 ? (
              <p className="text-sm text-slate-500">
                Click &quot;Compare vs Independent Estimate&quot; to generate deterministic findings.
              </p>
            ) : (
              quote.findings.map((f) => (
                <div key={f.id} className="rounded-md border p-4 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 font-semibold text-slate-900">
                      <AlertTriangle className="h-4 w-4 text-amber-600" />
                      {f.title}
                    </div>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs uppercase text-slate-700">
                      {f.severity} · {f.confidence} confidence
                    </span>
                  </div>
                  <p className="mt-1.5 text-slate-700">{f.explanation}</p>
                  <div className="mt-2 text-xs text-slate-500">
                    Evidence: <code>{JSON.stringify(f.evidence)}</code>
                  </div>
                  <div className="mt-2 rounded bg-slate-50 px-3 py-2 text-xs text-slate-700">
                    <strong>Suggested vendor question:</strong> {f.suggested_question}
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {allQuotes.length > 1 && (
          <Card>
            <CardHeader>
              <CardTitle>Multi-Quote Comparison ({allQuotes.length} quotes)</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-4">Vendor</th>
                    <th className="py-2 pr-4">Amount</th>
                    <th className="py-2 pr-4">Timeline</th>
                    <th className="py-2 pr-4">Findings</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {allQuotes.map((item) => (
                    <tr key={item.id}>
                      <td className="py-2 pr-4 font-medium">
                        <Link
                          href={`/projects/${params.id}/quotations/${item.id}`}
                          className="underline"
                        >
                          {item.vendor_name}
                        </Link>
                      </td>
                      <td className="py-2 pr-4">
                        {item.quoted_amount ? `${item.currency} ${item.quoted_amount}` : "not found"}
                      </td>
                      <td className="py-2 pr-4">
                        {item.timeline_weeks ? `${item.timeline_weeks} wks` : item.timeline_text}
                      </td>
                      <td className="py-2 pr-4">{item.findings.length}</td>
                      <td className="py-2 text-xs uppercase">{item.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
