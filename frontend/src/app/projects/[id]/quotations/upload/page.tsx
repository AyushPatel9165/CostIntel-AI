"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, FileText, ShieldAlert, Trash2, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorBanner, InlineAlert } from "@/components/ui/states";
import { createManualQuotation, uploadQuotationFile } from "@/lib/api";
import type { QuotationLineItem } from "@/types/quotation";

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ACCEPTED_EXTENSIONS = ["pdf", "docx", "xlsx", "csv", "png", "jpg", "jpeg"];
const CURRENCIES = ["INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD"];

function isAllowedFile(file: File) {
  const extension = file.name.split(".").pop()?.toLowerCase();
  return extension && ACCEPTED_EXTENSIONS.includes(extension);
}

function formatFileSize(bytes: number) {
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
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

export default function QuotationUploadPage() {
  const { id: projectId } = useParams<{ id: string }>();
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [useLlm, setUseLlm] = useState(false);
  const [llmConsent, setLlmConsent] = useState(false);
  const [manualVendor, setManualVendor] = useState("");
  const [manualAmount, setManualAmount] = useState("");
  const [manualCurrency, setManualCurrency] = useState("INR");
  const [manualScope, setManualScope] = useState("");
  const [lineItems, setLineItems] = useState<QuotationLineItem[]>([]);
  const [submitting, setSubmitting] = useState<"upload" | "manual" | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [draggingFile, setDraggingFile] = useState(false);

  function handleFileChange(selected: File | null) {
    setError(null);
    setValidationError(null);
    if (!selected) {
      setFile(null);
      return;
    }
    if (!isAllowedFile(selected)) {
      setFile(null);
      const input = document.getElementById("quotation-file") as HTMLInputElement | null;
      if (input) input.value = "";
      setValidationError("Choose a PDF, DOCX, XLSX, CSV, PNG, JPG, or JPEG file.");
      return;
    }
    if (selected.size > MAX_FILE_SIZE) {
      setFile(null);
      const input = document.getElementById("quotation-file") as HTMLInputElement | null;
      if (input) input.value = "";
      setValidationError("The quotation file must be 10 MB or smaller.");
      return;
    }
    setFile(selected);
  }

  function validateLineItems(items: QuotationLineItem[]) {
    const invalidIndex = items.findIndex((item) => {
      const amount = Number(item.amount);
      return item.title.trim().length === 0 || !Number.isFinite(amount) || amount < 0;
    });
    if (invalidIndex !== -1) {
      setValidationError(`Complete the title and a non-negative amount for line item ${invalidIndex + 1}.`);
      return false;
    }
    return true;
  }

  async function handleFileUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setValidationError("Choose a quotation file before uploading.");
      return;
    }
    if (useLlm && !llmConsent) {
      setValidationError("Consent is required before using external LLM extraction.");
      return;
    }

    setValidationError(null);
    setError(null);
    setSubmitting("upload");
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("use_llm", String(useLlm));
      formData.append("llm_consent", String(useLlm && llmConsent));
      const quotation = await uploadQuotationFile(projectId, formData);
      router.push(`/projects/${projectId}/quotations/${quotation.id}`);
    } catch (uploadError) {
      setError(uploadError);
    } finally {
      setSubmitting(null);
    }
  }

  async function handleManualSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!manualVendor.trim()) {
      setValidationError("Enter the vendor name.");
      return;
    }
    if (manualAmount.trim() && (!Number.isFinite(Number(manualAmount)) || Number(manualAmount) < 0)) {
      setValidationError("Quoted amount must be a non-negative number, or left blank.");
      return;
    }
    if (!validateLineItems(lineItems)) return;

    setValidationError(null);
    setError(null);
    setSubmitting("manual");
    try {
      const quotation = await createManualQuotation(projectId, {
        vendor_name: manualVendor.trim(),
        quoted_amount: manualAmount.trim() ? Number(manualAmount) : null,
        currency: manualCurrency,
        scope_summary: manualScope.trim() || "not found",
        line_items: lineItems.map((item) => ({
          title: item.title.trim(),
          category: item.category.trim() || "development",
          amount: Number(item.amount),
          currency: item.currency,
          is_recurring: item.is_recurring,
          notes: item.notes?.trim() || null,
        })),
      });
      router.push(`/projects/${projectId}/quotations/${quotation.id}`);
    } catch (manualError) {
      setError(manualError);
    } finally {
      setSubmitting(null);
    }
  }

  const busy = submitting !== null;

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Button variant="ghost" size="sm" asChild>
            <Link href={`/projects/${projectId}`}>
              <ArrowLeft className="h-4 w-4" />
              Back to project
            </Link>
          </Button>
          <h1 className="mt-2 text-2xl font-semibold">Add vendor quotation</h1>
          <p className="text-sm text-muted-foreground">
            Upload a document for extraction or enter the quotation manually.
          </p>
        </div>
      </header>

      {error !== null && <ErrorBanner error={error} />}
      {validationError && <InlineAlert title="Check the quotation details">{validationError}</InlineAlert>}
      {busy && (
        <div aria-busy="true">
          <InlineAlert status="info" title={submitting === "upload" ? "Uploading and processing" : "Saving manual quotation"}>
            {submitting === "upload"
              ? "The file is being validated and extracted. You will be taken to its review screen when processing returns."
              : "Saving the quotation and line items. You will be taken to its review screen when complete."}
          </InlineAlert>
          {submitting === "upload" && (
            <div
              className="mt-2 h-1.5 overflow-hidden rounded-full bg-muted"
              role="progressbar"
              aria-label="Quotation upload and extraction in progress"
              aria-valuetext="Processing"
            >
              <div className="h-full w-1/3 animate-pulse rounded-full bg-primary" />
            </div>
          )}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5" />
            Upload a quotation file
          </CardTitle>
          <CardDescription>
            PDF, DOCX, XLSX, CSV, PNG, JPG, or JPEG · 10 MB maximum. File type and contents are validated by the server.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleFileUpload} className="space-y-5">
            <div
              className={`space-y-2 rounded-lg border-2 border-dashed p-4 transition-colors ${
                draggingFile ? "border-primary bg-primary/5" : "border-border"
              }`}
              onDragOver={(event) => {
                event.preventDefault();
                if (!busy) setDraggingFile(true);
              }}
              onDragLeave={() => setDraggingFile(false)}
              onDrop={(event) => {
                event.preventDefault();
                setDraggingFile(false);
                if (!busy) handleFileChange(event.dataTransfer.files?.[0] || null);
              }}
            >
              <Label htmlFor="quotation-file">Quotation document</Label>
              <p className="text-sm text-muted-foreground">
                Drop a quotation file here, or choose one from your device.
              </p>
              <Input
                id="quotation-file"
                type="file"
                accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
                disabled={busy}
                onChange={(event) => handleFileChange(event.target.files?.[0] || null)}
              />
              {file && (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-border bg-muted/40 p-3">
                  <span className="flex min-w-0 items-center gap-2 text-sm">
                    <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <span className="truncate">{file.name}</span>
                    <span className="shrink-0 text-xs text-muted-foreground">{formatFileSize(file.size)}</span>
                  </span>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    disabled={busy}
                    onClick={() => {
                      setFile(null);
                      const input = document.getElementById("quotation-file") as HTMLInputElement | null;
                      if (input) input.value = "";
                    }}
                  >
                    <Trash2 className="h-4 w-4" />
                    Remove
                  </Button>
                </div>
              )}
            </div>

            <div className="space-y-3 rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
              <div className="flex items-start gap-2">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
                <p>
                  Quotations may contain confidential prices and commercial terms. Deterministic local extraction is the default.
                  If you opt in to external Gemini extraction, extracted quotation text may be sent to Google Gemini.
                </p>
              </div>
              <label className="flex items-start gap-2">
                <input
                  className="mt-1"
                  type="checkbox"
                  checked={useLlm}
                  disabled={busy}
                  onChange={(event) => {
                    setUseLlm(event.target.checked);
                    if (!event.target.checked) setLlmConsent(false);
                    setValidationError(null);
                  }}
                />
                <span>Use external Gemini extraction (optional)</span>
              </label>
              {useLlm && (
                <label className="ml-6 flex items-start gap-2 border-l border-amber-300 pl-3">
                  <input
                    className="mt-1"
                    type="checkbox"
                    checked={llmConsent}
                    disabled={busy}
                    onChange={(event) => {
                      setLlmConsent(event.target.checked);
                      setValidationError(null);
                    }}
                  />
                  <span>
                    I explicitly consent to sending this quotation&apos;s extracted text to Google Gemini for field extraction.
                  </span>
                </label>
              )}
            </div>

            <Button type="submit" disabled={busy || !file || (useLlm && !llmConsent)}>
              <Upload className="h-4 w-4" />
              {submitting === "upload" ? "Uploading and extracting..." : "Upload and review"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Enter quotation manually</CardTitle>
          <CardDescription>
            Use this option when extraction is unavailable or you prefer not to upload the document.
            Manual entry does not send data to an external LLM.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleManualSubmit} className="space-y-5">
            <div className="grid gap-4 md:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="manual-vendor">Vendor name</Label>
                <Input
                  id="manual-vendor"
                  required
                  disabled={busy}
                  value={manualVendor}
                  onChange={(event) => setManualVendor(event.target.value)}
                  placeholder="Vendor name"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="manual-amount">Quoted amount (optional)</Label>
                <Input
                  id="manual-amount"
                  type="number"
                  min="0"
                  step="0.01"
                  disabled={busy}
                  value={manualAmount}
                  onChange={(event) => setManualAmount(event.target.value)}
                  placeholder="Leave blank if unknown"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="manual-currency">Currency</Label>
                <select
                  id="manual-currency"
                  value={manualCurrency}
                  disabled={busy}
                  onChange={(event) => setManualCurrency(event.target.value)}
                  className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                >
                  {CURRENCIES.map((currency) => <option key={currency} value={currency}>{currency}</option>)}
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="manual-scope">Scope summary and terms</Label>
              <textarea
                id="manual-scope"
                rows={4}
                disabled={busy}
                value={manualScope}
                onChange={(event) => setManualScope(event.target.value)}
                placeholder="Modules, deliverables, exclusions, timeline, support, and payment terms..."
                className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
            </div>

            <div className="space-y-3 rounded-md border border-border p-4">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold">Line items (optional)</h3>
                  <p className="text-xs text-muted-foreground">Add one-time or recurring amounts.</p>
                </div>
                <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => setLineItems((items) => [...items, newLineItem()])}>
                  Add line item
                </Button>
              </div>
              {lineItems.map((item, index) => (
                <div key={index} className="grid gap-3 rounded-md border border-border p-3 md:grid-cols-6">
                  <div className="space-y-1 md:col-span-2">
                    <Label htmlFor={`manual-line-title-${index}`}>Description</Label>
                    <Input id={`manual-line-title-${index}`} disabled={busy} value={item.title} onChange={(event) => setLineItems((items) => items.map((current, i) => i === index ? { ...current, title: event.target.value } : current))} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor={`manual-line-category-${index}`}>Category</Label>
                    <Input id={`manual-line-category-${index}`} disabled={busy} value={item.category} onChange={(event) => setLineItems((items) => items.map((current, i) => i === index ? { ...current, category: event.target.value } : current))} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor={`manual-line-amount-${index}`}>Amount</Label>
                    <Input id={`manual-line-amount-${index}`} type="number" min="0" step="0.01" disabled={busy} value={item.amount} onChange={(event) => setLineItems((items) => items.map((current, i) => i === index ? { ...current, amount: event.target.value } : current))} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor={`manual-line-currency-${index}`}>Currency</Label>
                    <select id={`manual-line-currency-${index}`} disabled={busy} value={item.currency} onChange={(event) => setLineItems((items) => items.map((current, i) => i === index ? { ...current, currency: event.target.value } : current))} className="h-10 w-full rounded-md border border-input bg-card px-2 text-sm">
                      {CURRENCIES.map((currency) => <option key={currency} value={currency}>{currency}</option>)}
                    </select>
                  </div>
                  <div className="flex items-end justify-between gap-2">
                    <label className="flex items-center gap-2 pb-2 text-xs">
                      <input type="checkbox" disabled={busy} checked={item.is_recurring} onChange={(event) => setLineItems((items) => items.map((current, i) => i === index ? { ...current, is_recurring: event.target.checked } : current))} />
                      Recurring
                    </label>
                    <Button type="button" variant="ghost" size="sm" disabled={busy} aria-label={`Remove line item ${index + 1}`} onClick={() => setLineItems((items) => items.filter((_, i) => i !== index))}>
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="space-y-1 md:col-span-6">
                    <Label htmlFor={`manual-line-notes-${index}`}>Notes (optional)</Label>
                    <Input id={`manual-line-notes-${index}`} disabled={busy} value={item.notes || ""} onChange={(event) => setLineItems((items) => items.map((current, i) => i === index ? { ...current, notes: event.target.value } : current))} />
                  </div>
                </div>
              ))}
            </div>

            <Button type="submit" variant="outline" disabled={busy}>
              {submitting === "manual" ? "Saving quotation..." : "Save and review"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
