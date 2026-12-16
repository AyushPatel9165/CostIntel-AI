"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, BookOpen, Trash2, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import {
  deleteKnowledgeDocument,
  fetchKnowledgeDocuments,
  reindexKnowledgeDocument,
  uploadKnowledgeDocument,
} from "@/lib/api";
import type { KnowledgeDocumentItem } from "@/types/knowledge";

export default function AdminKnowledgeBasePage() {
  const [docs, setDocs] = useState<KnowledgeDocumentItem[]>([]);
  const [title, setTitle] = useState("");
  const [documentType, setDocumentType] = useState("methodology");
  const [sourceUrl, setSourceUrl] = useState("");
  const [publisher, setPublisher] = useState("");
  const [license, setLicense] = useState("CC-BY-4.0");
  const [retrievedAt, setRetrievedAt] = useState("2026-12-15");
  const [verificationStatus, setVerificationStatus] = useState("verified");
  const [visibility, setVisibility] = useState("global");
  const [contentText, setContentText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [actingOn, setActingOn] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setDocs(await fetchKnowledgeDocuments());
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleIngest(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (!file && !contentText.trim()) {
      setError(new Error("Add a document file or paste document text before ingestion."));
      return;
    }
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append("title", title);
      fd.append("document_type", documentType);
      fd.append("source_url", sourceUrl);
      fd.append("publisher", publisher);
      fd.append("license", license);
      fd.append("retrieved_at", retrievedAt);
      fd.append("verification_status", verificationStatus);
      fd.append("visibility", visibility);
      if (contentText.trim()) fd.append("content_text", contentText.trim());
      if (file) fd.append("file", file);

      await uploadKnowledgeDocument(fd);
      setNotice("Document ingested. Its current processing status is shown in the registry below.");
      setTitle("");
      setSourceUrl("");
      setPublisher("");
      setContentText("");
      setFile(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ingestion failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReindex(documentId: string) {
    setActingOn(documentId);
    setError(null);
    setNotice(null);
    try {
      const updated = await reindexKnowledgeDocument(documentId);
      setDocs((current) => current.map((doc) => doc.id === updated.id ? updated : doc));
      setNotice(`Reindex requested. Current status: ${updated.ingestion_status}.`);
    } catch (actionError) {
      setError(actionError);
    } finally {
      setActingOn(null);
    }
  }

  async function handleDelete(documentId: string) {
    setActingOn(documentId);
    setError(null);
    setNotice(null);
    try {
      await deleteKnowledgeDocument(documentId);
      setDocs((current) => current.filter((doc) => doc.id !== documentId));
      setNotice("Knowledge document deleted.");
    } catch (actionError) {
      setError(actionError);
    } finally {
      setActingOn(null);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-6xl space-y-6 px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/admin">
                <ArrowLeft className="h-4 w-4" />
                Admin Data
              </Link>
            </Button>
            <div>
              <h1 className="text-xl font-semibold text-slate-900">Admin Knowledge Base (RAG)</h1>
              <p className="text-xs text-slate-500">
                Ingest verified methodology, technology guidance, and checklist documents into FAISS/keyword index.
              </p>
            </div>
          </div>
          <Button variant="outline" size="sm" asChild>
            <Link href="/data-sources">Data Source Explorer</Link>
          </Button>
        </div>

        {error !== null && <ErrorBanner error={error} />}
        {notice && <div role="status" className="rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">{notice}</div>}

        <Card>
          <CardHeader>
            <CardTitle>Ingest Knowledge Document</CardTitle>
            <CardDescription>
              Upload PDF/DOCX/MD/TXT or paste text with required provenance metadata.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleIngest} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-1.5">
                  <Label>Title</Label>
                  <Input required value={title} onChange={(e) => setTitle(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label>Document Type</Label>
                  <select
                    value={documentType}
                    onChange={(e) => setDocumentType(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  >
                    <option value="methodology">Methodology</option>
                    <option value="technology_guidance">Technology Guidance</option>
                    <option value="vendor_checklist">Vendor Checklist</option>
                    <option value="pricing_reference">Pricing Reference</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label>Source URL</Label>
                  <Input
                    required
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                    placeholder="https://..."
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Publisher</Label>
                  <Input required value={publisher} onChange={(e) => setPublisher(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label>License</Label>
                  <Input required value={license} onChange={(e) => setLicense(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label>Retrieved Date</Label>
                  <Input
                    type="date"
                    required
                    value={retrievedAt}
                    onChange={(e) => setRetrievedAt(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Verification Status</Label>
                  <select
                    value={verificationStatus}
                    onChange={(e) => setVerificationStatus(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  >
                    <option value="verified">verified</option>
                    <option value="third_party">third_party</option>
                    <option value="self_reported">self_reported</option>
                    <option value="estimated">estimated</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label>Visibility</Label>
                  <select
                    value={visibility}
                    onChange={(e) => setVisibility(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  >
                    <option value="global">Global</option>
                    <option value="org_private">Organization-Private</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label>File (PDF/DOCX/MD/TXT)</Label>
                  <Input
                    type="file"
                    accept=".pdf,.docx,.md,.txt"
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label>Or Paste Document Text</Label>
                <textarea
                  rows={3}
                  value={contentText}
                  onChange={(e) => setContentText(e.target.value)}
                  placeholder="Paste verified methodology or guidance text..."
                  className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                />
              </div>

              <Button type="submit" disabled={submitting || (!file && !contentText.trim())}>
                <Upload className="h-4 w-4" />
                {submitting ? "Ingesting..." : "Ingest & Index Document"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BookOpen className="h-4 w-4" />
              Indexed Knowledge Documents ({docs.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {loading ? <TableSkeleton rows={5} columns={6} /> : error !== null && docs.length === 0 ? (
              <p className="text-sm text-muted-foreground">Document list is unavailable. Retry using the alert above.</p>
            ) : docs.length === 0 ? (
              <EmptyState title="No indexed documents" description="Ingest a verified document above to add it to the knowledge registry." className="min-h-40" />
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Title</th>
                    <th className="py-2 pr-3">Visibility</th>
                    <th className="py-2 pr-3">Verification</th>
                    <th className="py-2 pr-3">Ingestion</th>
                    <th className="py-2 pr-3">Chunks</th>
                    <th className="py-2 pr-3">Updated</th>
                    <th className="py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {docs.map((d) => (
                    <tr key={d.id}>
                      <td className="py-2 pr-3 font-medium">
                        {d.title}{" "}
                        {d.is_demo && (
                          <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-800">
                            DEMO
                          </span>
                        )}
                      </td>
                      <td className="py-2 pr-3 text-xs">{d.visibility}</td>
                      <td className="py-2 pr-3 text-xs uppercase">{d.verification_status}</td>
                      <td className="py-2 pr-3 text-xs">{d.ingestion_status}</td>
                      <td className="py-2 pr-3">{d.chunk_count}</td>
                      <td className="py-2 pr-3 text-xs text-muted-foreground">{d.updated_at}</td>
                      <td className="py-2 text-right">
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={actingOn !== null || submitting}
                          onClick={() => void handleReindex(d.id)}
                        >
                          {actingOn === d.id ? "Working..." : "Reindex"}
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={actingOn !== null || submitting}
                          onClick={() => void handleDelete(d.id)}
                          aria-label={`Delete ${d.title}`}
                        >
                          <Trash2 className="h-4 w-4 text-slate-500" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
