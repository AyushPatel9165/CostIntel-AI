"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, ShieldAlert, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { createManualQuotation, uploadQuotationFile } from "@/lib/api";

export default function QuotationUploadPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [useLlm, setUseLlm] = useState(false);
  const [llmConsent, setLlmConsent] = useState(false);
  const [manualVendor, setManualVendor] = useState("");
  const [manualAmount, setManualAmount] = useState("");
  const [manualCurrency, setManualCurrency] = useState("INR");
  const [manualScope, setManualScope] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFileUpload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!file) return;
    setError(null);
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("use_llm", String(useLlm));
      fd.append("llm_consent", String(llmConsent));
      const q = await uploadQuotationFile(params.id, fd);
      router.push(`/projects/${params.id}/quotations/${q.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleManualSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const q = await createManualQuotation(params.id, {
        vendor_name: manualVendor || "not found",
        quoted_amount: manualAmount ? Number(manualAmount) : null,
        currency: manualCurrency,
        scope_summary: manualScope || "not found",
      });
      router.push(`/projects/${params.id}/quotations/${q.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Manual creation failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-4xl space-y-6 px-6">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
          <span className="text-sm font-medium text-slate-700">Upload Vendor Quotation</span>
        </div>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Upload Quotation File</CardTitle>
            <CardDescription>
              Accepted formats: PDF, DOCX, XLSX, CSV, PNG, JPG (max 10 MB). Stored privately per
              organization with magic-byte validation.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleFileUpload} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="quoteFile">Quotation Document</Label>
                <Input
                  id="quoteFile"
                  type="file"
                  accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
                  required
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
              </div>

              <div className="space-y-2 rounded-md border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <div className="flex items-start gap-2">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <span>
                    Vendor quotations contain confidential pricing and commercial terms. By default,
                    extraction runs locally via deterministic rules. Enable external Gemini free-tier
                    extraction only with explicit consent.
                  </span>
                </div>
                <label className="flex items-center gap-2 font-medium">
                  <input
                    type="checkbox"
                    checked={useLlm}
                    onChange={(e) => {
                      setUseLlm(e.target.checked);
                      if (!e.target.checked) setLlmConsent(false);
                    }}
                  />
                  Use Gemini free-tier LLM for field extraction (optional)
                </label>
                {useLlm && (
                  <label className="flex items-center gap-2 pl-4 text-amber-950">
                    <input
                      type="checkbox"
                      checked={llmConsent}
                      onChange={(e) => setLlmConsent(e.target.checked)}
                    />
                    I consent to sending extracted quotation text to Google Gemini free tier.
                  </label>
                )}
              </div>

              <Button type="submit" disabled={loading || !file || (useLlm && !llmConsent)}>
                <Upload className="h-4 w-4" />
                {loading ? "Uploading & Extracting..." : "Upload & Extract Quotation"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Manual Entry Fallback</CardTitle>
            <CardDescription>
              Use manual entry for scanned image quotations when local OCR is unavailable.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleManualSubmit} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-1.5">
                  <Label>Vendor Name</Label>
                  <Input
                    required
                    value={manualVendor}
                    onChange={(e) => setManualVendor(e.target.value)}
                    placeholder="Acme IT Services"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Quoted Amount</Label>
                  <Input
                    type="number"
                    step="0.01"
                    required
                    value={manualAmount}
                    onChange={(e) => setManualAmount(e.target.value)}
                    placeholder="450000"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Currency</Label>
                  <select
                    value={manualCurrency}
                    onChange={(e) => setManualCurrency(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    {["INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD"].map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="space-y-1.5">
                <Label>Scope Summary</Label>
                <textarea
                  rows={3}
                  value={manualScope}
                  onChange={(e) => setManualScope(e.target.value)}
                  placeholder="Modules, testing, deployment, and support terms..."
                  className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                />
              </div>
              <Button type="submit" variant="outline" disabled={loading}>
                Save Manual Quotation
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
