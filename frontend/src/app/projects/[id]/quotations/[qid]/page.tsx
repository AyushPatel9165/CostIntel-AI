"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { AlertTriangle, ArrowLeft, Plus, Save, Scale, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { formatCurrency } from "@/components/ui/formatted-value";
import { CardGridSkeleton, EmptyState, ErrorBanner, InlineAlert } from "@/components/ui/states";
import {
  compareQuotation,
  fetchProjectQuotations,
  fetchQuotation,
  updateQuotation,
} from "@/lib/api";
import type { QuotationLineItem, QuotationRecord } from "@/types/quotation";

const CURRENCIES = ["INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD"];

function asFiniteNumber(value: unknown): number | null {
  if (typeof value !== "number" && typeof value !== "string") return null;
  if (String(value).trim() === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function asText(value: unknown): string | null {
  if (typeof value === "string" && value.trim()) return value;
  return null;
}

function formatAmount(value: unknown, currency: string) {
  const amount = asFiniteNumber(value);
  if (amount === null) return "Not available";
  if (!CURRENCIES.includes(currency)) return `${amount.toLocaleString()} ${currency || ""}`.trim();
  return formatCurrency(amount, currency);
}

function toList(value: string) {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

function newLineItem(): QuotationLineItem {
  return {
    title: "",
    category: "development",
    amount: 0,
    currency: "INR",
    is_recurring: false,
    notes: "",
  };
}

function getSeverityStyle(severity: string) {
  if (severity === "high") return "border-red-200 bg-red-50 text-red-800";
  if (severity === "medium") return "border-amber-200 bg-amber-50 text-amber-900";
  return "border-emerald-200 bg-emerald-50 text-emerald-800";
}

export default function QuotationAnalysisPage() {
  const params = useParams<{ id: string; qid: string }>();
  const projectId = params.id;
  const quotationId = params.qid;
  const [quote, setQuote] = useState<QuotationRecord | null>(null);
  const [allQuotes, setAllQuotes] = useState<QuotationRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<"save" | "compare" | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  const loadQuotation = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [quotation, quotations] = await Promise.all([
        fetchQuotation(quotationId),
        fetchProjectQuotations(projectId),
      ]);
      setQuote(quotation);
      setAllQuotes(quotations);
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, [projectId, quotationId]);

  useEffect(() => {
    void loadQuotation();
  }, [loadQuotation]);

  function updateQuote(patch: Partial<QuotationRecord>) {
    setQuote((current) => current ? { ...current, ...patch } : current);
    setValidationError(null);
  }

  function validateQuotation() {
    if (!quote?.vendor_name.trim()) {
      setValidationError("Enter a vendor name before saving.");
      return false;
    }
    if (quote.quoted_amount !== null) {
      const amount = asFiniteNumber(quote.quoted_amount);
      if (amount === null || amount < 0) {
        setValidationError("Quoted amount must be a non-negative number, or left blank.");
        return false;
      }
    }
    if (quote.timeline_weeks !== null) {
      const weeks = asFiniteNumber(quote.timeline_weeks);
      if (weeks === null || weeks < 0) {
        setValidationError("Timeline in weeks must be a non-negative number, or left blank.");
        return false;
      }
    }
    if (quote.recurring_charges !== null) {
      const recurringCharges = asFiniteNumber(quote.recurring_charges);
      if (recurringCharges === null || recurringCharges < 0) {
        setValidationError("Recurring charges must be a non-negative number, or left blank.");
        return false;
      }
    }
    const invalidIndex = quote.line_items.findIndex((item) => {
      const amount = asFiniteNumber(item.amount);
      return !item.title.trim() || amount === null || amount < 0;
    });
    if (invalidIndex !== -1) {
      setValidationError(`Complete the title and a non-negative amount for line item ${invalidIndex + 1}.`);
      return false;
    }
    return true;
  }

  async function persistQuote() {
    if (!quote || !validateQuotation()) return null;
    return updateQuotation(quote.id, {
      vendor_name: quote.vendor_name.trim(),
      quoted_amount: quote.quoted_amount === null ? null : Number(quote.quoted_amount),
      currency: quote.currency.trim().toUpperCase(),
      scope_summary: quote.scope_summary,
      modules: quote.modules,
      timeline_weeks: quote.timeline_weeks === null ? null : Number(quote.timeline_weeks),
      timeline_text: quote.timeline_text,
      team_composition: quote.team_composition,
      technology_stack: quote.technology_stack,
      infrastructure: quote.infrastructure,
      maintenance_terms: quote.maintenance_terms,
      payment_terms: quote.payment_terms,
      exclusions: quote.exclusions,
      warranty: quote.warranty,
      support_terms: quote.support_terms,
      recurring_charges: quote.recurring_charges,
      recurring_charges_note: quote.recurring_charges_note,
      line_items: quote.line_items.map((item) => ({
        title: item.title.trim(),
        category: item.category.trim() || "development",
        amount: Number(item.amount),
        currency: item.currency,
        is_recurring: item.is_recurring,
        notes: item.notes?.trim() || null,
      })),
    });
  }

  async function handleSave() {
    if (!quote) return;
    setBusy("save");
    setError(null);
    setValidationError(null);
    try {
      const updated = await persistQuote();
      if (updated) setQuote(updated);
    } catch (saveError) {
      setError(saveError);
    } finally {
      setBusy(null);
    }
  }

  async function handleCompare() {
    if (!quote) return;
    setBusy("compare");
    setError(null);
    setValidationError(null);
    try {
      const saved = await persistQuote();
      if (!saved) return;
      setQuote(saved);
      const compared = await compareQuotation(saved.id);
      setQuote(compared);
      setAllQuotes(await fetchProjectQuotations(projectId));
    } catch (compareError) {
      setError(compareError);
    } finally {
      setBusy(null);
    }
  }

  function updateLineItem(index: number, patch: Partial<QuotationLineItem>) {
    if (!quote) return;
    updateQuote({
      line_items: quote.line_items.map((item, itemIndex) => (
        index === itemIndex ? { ...item, ...patch } : item
      )),
    });
  }

  if (loading) {
    return <div className="mx-auto max-w-6xl space-y-6 px-6 py-8"><CardGridSkeleton cards={4} /></div>;
  }

  if (!quote) {
    return (
      <div className="mx-auto max-w-3xl space-y-4 px-6 py-10">
        <ErrorBanner error={error || new Error("Quotation not found")} onRetry={() => void loadQuotation()} />
        <Button variant="outline" asChild><Link href={`/projects/${projectId}`}>Back to project</Link></Button>
      </div>
    );
  }

  const summary = quote.comparison_summary;
  const estimateCurrency = asText(summary?.estimate_currency) || quote.currency;
  const normalizedAmount = summary?.quoted_amount_normalized;
  const estimateMinimum = summary?.minimum_estimate;
  const estimateExpected = summary?.expected_estimate;
  const estimatePremium = summary?.premium_estimate;
  const variance = asFiniteNumber(summary?.variance_vs_expected_pct);
  const fx = summary?.fx_conversion;
  const fxRecord = typeof fx === "object" && fx !== null && !Array.isArray(fx)
    ? fx as Record<string, unknown>
    : null;
  const hasComparison = summary !== null && Object.keys(summary).length > 0;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button variant="ghost" size="sm" asChild>
            <Link href={`/projects/${projectId}`}>
              <ArrowLeft className="h-4 w-4" />
              Back to project
            </Link>
          </Button>
          <h1 className="mt-2 text-2xl font-semibold">Quotation review</h1>
          <p className="text-sm text-muted-foreground">
            {quote.vendor_name} · Extractor: {quote.extraction_provider} · Status: {quote.status}
            {quote.ocr_status === "unavailable" ? " · OCR unavailable; review or enter fields manually" : ""}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={handleSave} disabled={busy !== null}>
            <Save className="h-4 w-4" />
            {busy === "save" ? "Saving..." : "Save edits"}
          </Button>
          <Button onClick={handleCompare} disabled={busy !== null}>
            <Scale className="h-4 w-4" />
            {busy === "compare" ? "Saving and comparing..." : "Compare with estimate"}
          </Button>
        </div>
      </header>

      {error !== null && <ErrorBanner error={error} onRetry={() => void loadQuotation()} />}
      {validationError && <InlineAlert title="Check the quotation details">{validationError}</InlineAlert>}
      {busy && (
        <InlineAlert status="info" title={busy === "compare" ? "Saving and comparing" : "Saving quotation"}>
          {busy === "compare"
            ? "Your current edits are saved first, then compared with the latest independent estimate."
            : "Your quotation fields and line items are being saved."}
        </InlineAlert>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Quotation and vendor details</CardTitle>
          <CardDescription>Edit extracted values and verify all terms before comparison. List fields accept comma-separated values.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-3">
          <div className="space-y-1.5">
            <Label htmlFor="vendor-name">Vendor name</Label>
            <Input id="vendor-name" disabled={busy !== null} value={quote.vendor_name} onChange={(event) => updateQuote({ vendor_name: event.target.value })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="quoted-amount">Quoted amount</Label>
            <Input id="quoted-amount" type="number" min="0" step="0.01" disabled={busy !== null} value={quote.quoted_amount ?? ""} onChange={(event) => updateQuote({ quoted_amount: event.target.value ? event.target.value : null })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="quote-currency">Currency</Label>
            <select id="quote-currency" disabled={busy !== null} value={quote.currency} onChange={(event) => updateQuote({ currency: event.target.value })} className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm">
              {!CURRENCIES.includes(quote.currency) && <option value={quote.currency}>{quote.currency} (current)</option>}
              {CURRENCIES.map((currency) => <option key={currency} value={currency}>{currency}</option>)}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="timeline-weeks">Timeline (weeks)</Label>
            <Input id="timeline-weeks" type="number" min="0" step="0.1" disabled={busy !== null} value={quote.timeline_weeks ?? ""} onChange={(event) => updateQuote({ timeline_weeks: event.target.value ? event.target.value : null })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="timeline-text">Timeline details</Label>
            <Input id="timeline-text" disabled={busy !== null} value={quote.timeline_text} onChange={(event) => updateQuote({ timeline_text: event.target.value })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="team-composition">Team composition</Label>
            <Input id="team-composition" disabled={busy !== null} value={quote.team_composition} onChange={(event) => updateQuote({ team_composition: event.target.value })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="modules">Modules</Label>
            <Input id="modules" disabled={busy !== null} value={quote.modules.join(", ")} onChange={(event) => updateQuote({ modules: toList(event.target.value) })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="technology-stack">Technology stack</Label>
            <Input id="technology-stack" disabled={busy !== null} value={quote.technology_stack.join(", ")} onChange={(event) => updateQuote({ technology_stack: toList(event.target.value) })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="exclusions">Exclusions</Label>
            <Input id="exclusions" disabled={busy !== null} value={quote.exclusions.join(", ")} onChange={(event) => updateQuote({ exclusions: toList(event.target.value) })} />
          </div>
          <div className="space-y-1.5 md:col-span-3">
            <Label htmlFor="scope-summary">Scope summary and terms</Label>
            <textarea id="scope-summary" rows={4} disabled={busy !== null} value={quote.scope_summary} onChange={(event) => updateQuote({ scope_summary: event.target.value })} className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
          </div>
          <div className="space-y-1.5 md:col-span-3">
            <Label htmlFor="infrastructure">Infrastructure</Label>
            <textarea id="infrastructure" rows={2} disabled={busy !== null} value={quote.infrastructure} onChange={(event) => updateQuote({ infrastructure: event.target.value })} className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="maintenance-terms">Maintenance terms</Label>
            <textarea id="maintenance-terms" rows={3} disabled={busy !== null} value={quote.maintenance_terms} onChange={(event) => updateQuote({ maintenance_terms: event.target.value })} className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="payment-terms">Payment terms</Label>
            <textarea id="payment-terms" rows={3} disabled={busy !== null} value={quote.payment_terms} onChange={(event) => updateQuote({ payment_terms: event.target.value })} className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="warranty">Warranty</Label>
            <textarea id="warranty" rows={3} disabled={busy !== null} value={quote.warranty} onChange={(event) => updateQuote({ warranty: event.target.value })} className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="support-terms">Support terms</Label>
            <textarea id="support-terms" rows={3} disabled={busy !== null} value={quote.support_terms} onChange={(event) => updateQuote({ support_terms: event.target.value })} className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="recurring-charges">Recurring charges</Label>
            <Input id="recurring-charges" type="number" min="0" step="0.01" disabled={busy !== null} value={quote.recurring_charges ?? ""} onChange={(event) => updateQuote({ recurring_charges: event.target.value ? event.target.value : null })} />
          </div>
          <div className="space-y-1.5 md:col-span-2">
            <Label htmlFor="recurring-note">Recurring charge details</Label>
            <Input id="recurring-note" disabled={busy !== null} value={quote.recurring_charges_note} onChange={(event) => updateQuote({ recurring_charges_note: event.target.value })} />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle>Line items ({quote.line_items.length})</CardTitle>
              <CardDescription>Each item is saved with its own currency, recurrence flag, and notes.</CardDescription>
            </div>
            <Button type="button" size="sm" variant="outline" disabled={busy !== null} onClick={() => updateQuote({ line_items: [...quote.line_items, newLineItem()] })}>
              <Plus className="h-4 w-4" />
              Add line item
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          {quote.line_items.length === 0 ? (
            <EmptyState title="No line items" description="Add itemized costs from the vendor quotation, or leave this section empty if the quote has no itemization." />
          ) : quote.line_items.map((item, index) => (
            <div key={item.id || `line-${index}`} className="grid gap-3 rounded-md border border-border p-4 md:grid-cols-6">
              <div className="space-y-1.5 md:col-span-2">
                <Label htmlFor={`line-title-${index}`}>Description</Label>
                <Input id={`line-title-${index}`} disabled={busy !== null} value={item.title} onChange={(event) => updateLineItem(index, { title: event.target.value })} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`line-category-${index}`}>Category</Label>
                <Input id={`line-category-${index}`} disabled={busy !== null} value={item.category} onChange={(event) => updateLineItem(index, { category: event.target.value })} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`line-amount-${index}`}>Amount</Label>
                <Input id={`line-amount-${index}`} type="number" min="0" step="0.01" disabled={busy !== null} value={item.amount} onChange={(event) => updateLineItem(index, { amount: event.target.value })} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`line-currency-${index}`}>Currency</Label>
                <select id={`line-currency-${index}`} disabled={busy !== null} value={item.currency} onChange={(event) => updateLineItem(index, { currency: event.target.value })} className="h-10 w-full rounded-md border border-input bg-card px-2 text-sm">
                  {!CURRENCIES.includes(item.currency) && <option value={item.currency}>{item.currency} (current)</option>}
                  {CURRENCIES.map((currency) => <option key={currency} value={currency}>{currency}</option>)}
                </select>
              </div>
              <div className="flex items-end justify-between gap-2">
                <label className="flex items-center gap-2 pb-2 text-xs">
                  <input type="checkbox" disabled={busy !== null} checked={item.is_recurring} onChange={(event) => updateLineItem(index, { is_recurring: event.target.checked })} />
                  Recurring
                </label>
                <Button type="button" variant="ghost" size="sm" disabled={busy !== null} aria-label={`Remove line item ${index + 1}`} onClick={() => updateQuote({ line_items: quote.line_items.filter((_, itemIndex) => itemIndex !== index) })}>
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
              <div className="space-y-1.5 md:col-span-6">
                <Label htmlFor={`line-notes-${index}`}>Notes</Label>
                <Input id={`line-notes-${index}`} disabled={busy !== null} value={item.notes || ""} onChange={(event) => updateLineItem(index, { notes: event.target.value })} />
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Estimate comparison</CardTitle>
          <CardDescription>Quote amounts are normalized to the estimate currency when comparison data provides it.</CardDescription>
        </CardHeader>
        <CardContent>
          {hasComparison ? (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <MetricCard title="Original quote" value={formatAmount(quote.quoted_amount, quote.currency)} />
                <MetricCard title="Normalized quote" value={formatAmount(normalizedAmount, estimateCurrency)} />
                <MetricCard title="Independent expected" value={formatAmount(estimateExpected, estimateCurrency)} />
                <MetricCard title="Variance vs expected" value={variance === null ? "Not available" : `${variance > 0 ? "+" : ""}${variance.toFixed(2)}%`} />
              </div>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <MetricCard title="Independent minimum" value={formatAmount(estimateMinimum, estimateCurrency)} />
                <MetricCard title="Independent premium" value={formatAmount(estimatePremium, estimateCurrency)} />
              </div>
              {variance !== null && (
                <p className="mt-3 text-sm text-muted-foreground">
                  The normalized vendor quote is {variance >= 0 ? `${variance.toFixed(2)}% above` : `${Math.abs(variance).toFixed(2)}% below`} the independent expected amount.
                </p>
              )}
              {fxRecord && (
                <div className="mt-4 rounded-md border border-border bg-muted/30 p-4 text-sm">
                  <h3 className="font-medium">Foreign exchange conversion</h3>
                  <dl className="mt-2 grid gap-2 sm:grid-cols-2">
                    <ComparisonField label="From" value={asText(fxRecord.from_currency)} />
                    <ComparisonField label="To" value={asText(fxRecord.to_currency)} />
                    <ComparisonField label="Rate" value={asText(String(fxRecord.rate ?? ""))} />
                    <ComparisonField label="Rate timestamp" value={asText(fxRecord.rate_timestamp)} />
                  </dl>
                </div>
              )}
            </>
          ) : (
            <EmptyState
              title="No comparison yet"
              description="Save and compare this quotation with the latest independent project estimate to see normalized amounts, scenario totals, FX details, and variance."
              primaryAction={busy === null ? { label: "Save and compare", onClick: () => void handleCompare() } : undefined}
            />
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-amber-600" />
            Risk findings ({quote.findings.length})
          </CardTitle>
          <CardDescription>Evidence-backed observations and suggested vendor questions.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {quote.findings.length === 0 ? (
            <EmptyState
              title="No findings recorded"
              description={hasComparison ? "No risk findings were returned for this comparison." : "Run a comparison to check the quotation against the independent estimate."}
            />
          ) : quote.findings.map((finding) => (
            <article key={finding.id} className="rounded-md border border-border p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold">{finding.title}</h3>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className={`rounded-full border px-2.5 py-1 font-medium uppercase ${getSeverityStyle(finding.severity)}`}>{finding.severity}</span>
                  <span className="rounded-full bg-muted px-2.5 py-1">{finding.confidence} confidence</span>
                  <span className="rounded-full bg-muted px-2.5 py-1">{finding.finding_type}</span>
                </div>
              </div>
              <p className="mt-3 text-sm text-muted-foreground">{finding.explanation}</p>
              <div className="mt-3 rounded-md bg-muted/50 p-3">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Evidence</h4>
                {Object.keys(finding.evidence).length === 0 ? (
                  <p className="mt-1 text-sm text-muted-foreground">No evidence details supplied.</p>
                ) : (
                  <dl className="mt-2 space-y-1.5 text-sm">
                    {Object.entries(finding.evidence).map(([key, value]) => (
                      <div key={key} className="grid gap-1 sm:grid-cols-[10rem_1fr]">
                        <dt className="font-medium">                        {key.replace(/_/g, " ")}</dt>
                        <dd className="break-words text-muted-foreground">
                          {typeof value === "string" || typeof value === "number" || typeof value === "boolean"
                            ? String(value)
                            : JSON.stringify(value)}
                        </dd>
                      </div>
                    ))}
                  </dl>
                )}
              </div>
              <div className="mt-3 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">
                <strong>Suggested vendor question:</strong> {finding.suggested_question}
              </div>
            </article>
          ))}
        </CardContent>
      </Card>

      {allQuotes.length > 1 && (
        <Card>
          <CardHeader>
            <CardTitle>Other project quotations ({allQuotes.length - 1})</CardTitle>
            <CardDescription>Open another quotation for a side-by-side review.</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full min-w-[36rem] text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-muted-foreground">
                  <th className="py-2 pr-4">Vendor</th>
                  <th className="py-2 pr-4">Amount</th>
                  <th className="py-2 pr-4">Timeline</th>
                  <th className="py-2 pr-4">Findings</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {allQuotes.filter((item) => item.id !== quote.id).map((item) => (
                  <tr key={item.id}>
                    <td className="py-2 pr-4 font-medium"><Link className="underline" href={`/projects/${projectId}/quotations/${item.id}`}>{item.vendor_name}</Link></td>
                    <td className="py-2 pr-4">{item.quoted_amount === null ? "Not available" : formatAmount(item.quoted_amount, item.currency)}</td>
                    <td className="py-2 pr-4">{item.timeline_weeks ? `${item.timeline_weeks} weeks` : item.timeline_text || "Not available"}</td>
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
  );
}

function MetricCard({ title, value }: { title: string; value: string }) {
  return (
    <div className="rounded-md border border-border p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{title}</p>
      <p className="mt-2 break-words text-lg font-semibold tabular-nums">{value}</p>
    </div>
  );
}

function ComparisonField({ label, value }: { label: string; value: string | null }) {
  return (
    <div>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="font-medium">{value || "Not available"}</dd>
    </div>
  );
}
