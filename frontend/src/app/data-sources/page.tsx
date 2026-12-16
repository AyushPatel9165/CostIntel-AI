"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import { fetchDatasets, fetchKnowledgeDocuments, fetchPricingSources } from "@/lib/api";
import type { KnowledgeDocumentItem } from "@/types/knowledge";
import type { DatasetInventoryRecord, PricingSource } from "@/types/pricing";

type RegistryTab = "knowledge" | "sources" | "datasets";

function isForbidden(error: unknown) {
  return typeof error === "object" && error !== null && "status" in error
    && Number((error as { status?: unknown }).status) === 403;
}

export default function DataSourceExplorerPage() {
  const [tab, setTab] = useState<RegistryTab>("knowledge");
  const [docs, setDocs] = useState<KnowledgeDocumentItem[]>([]);
  const [sources, setSources] = useState<PricingSource[]>([]);
  const [datasets, setDatasets] = useState<DatasetInventoryRecord[]>([]);
  const [loadingPublic, setLoadingPublic] = useState(true);
  const [loadingAdmin, setLoadingAdmin] = useState(true);
  const [publicError, setPublicError] = useState<unknown>(null);
  const [adminError, setAdminError] = useState<unknown>(null);

  const loadData = useCallback(async () => {
    setLoadingPublic(true);
    setLoadingAdmin(true);
    setPublicError(null);
    setAdminError(null);
    const [knowledgeResult, sourcesResult, datasetsResult] = await Promise.allSettled([
      fetchKnowledgeDocuments(),
      fetchPricingSources(),
      fetchDatasets(),
    ]);

    if (knowledgeResult.status === "fulfilled") setDocs(knowledgeResult.value);
    else setPublicError(knowledgeResult.reason);
    setLoadingPublic(false);

    const failedAdminRequest = sourcesResult.status === "rejected"
      ? sourcesResult.reason
      : datasetsResult.status === "rejected"
        ? datasetsResult.reason
        : null;
    if (sourcesResult.status === "fulfilled") setSources(sourcesResult.value);
    if (datasetsResult.status === "fulfilled") setDatasets(datasetsResult.value);
    if (failedAdminRequest !== null) setAdminError(failedAdminRequest);
    setLoadingAdmin(false);
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const knowledgeTab = (
    <div className="overflow-x-auto">
      {loadingPublic ? <TableSkeleton rows={5} columns={5} /> : publicError !== null ? (
        <ErrorBanner error={publicError} onRetry={() => void loadData()} />
      ) : docs.length === 0 ? (
        <EmptyState title="No knowledge documents" description="No public or organization-visible knowledge documents were returned." className="min-h-40" />
      ) : (
        <table className="w-full text-left text-sm">
          <thead><tr className="border-b text-xs uppercase text-muted-foreground"><th className="py-2 pr-3">Title</th><th className="py-2 pr-3">Publisher / License</th><th className="py-2 pr-3">Verification</th><th className="py-2 pr-3">Last updated</th><th className="py-2">Source</th></tr></thead>
          <tbody className="divide-y">
            {docs.map((doc) => (
              <tr key={doc.id}>
                <td className="py-2.5 pr-3 font-medium">{doc.title}{doc.is_demo && <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-900">DEMO</span>}</td>
                <td className="py-2.5 pr-3 text-xs">{doc.publisher} · {doc.license}</td>
                <td className="py-2.5 pr-3 text-xs uppercase">{doc.verification_status}</td>
                <td className="py-2.5 pr-3 text-xs text-muted-foreground">{doc.retrieved_at}</td>
                <td className="py-2.5 text-xs">{doc.source_url ? <a href={doc.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline">Open source <ExternalLink className="h-3 w-3" /></a> : "Not provided"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button variant="ghost" size="sm" asChild><Link href="/dashboard"><ArrowLeft className="h-4 w-4" />Dashboard</Link></Button>
          <h1 className="mt-2 text-2xl font-semibold">Data source explorer</h1>
          <p className="text-sm text-muted-foreground">Review public knowledge records and restricted administrative registries.</p>
        </div>
        <Button variant="outline" onClick={() => void loadData()} disabled={loadingPublic || loadingAdmin}>Refresh data</Button>
      </header>

      {adminError !== null && !isForbidden(adminError) && <ErrorBanner error={adminError} onRetry={() => void loadData()} />}

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Data registries">
        <Button role="tab" aria-selected={tab === "knowledge"} variant={tab === "knowledge" ? "default" : "outline"} onClick={() => setTab("knowledge")}>Knowledge documents ({loadingPublic ? "…" : docs.length})</Button>
        <Button role="tab" aria-selected={tab === "sources"} variant={tab === "sources" ? "default" : "outline"} onClick={() => setTab("sources")}>Pricing sources ({loadingAdmin ? "…" : sources.length})</Button>
        <Button role="tab" aria-selected={tab === "datasets"} variant={tab === "datasets" ? "default" : "outline"} onClick={() => setTab("datasets")}>Datasets ({loadingAdmin ? "…" : datasets.length})</Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{tab === "knowledge" ? "Knowledge documents" : tab === "sources" ? "Pricing sources" : "Datasets"}</CardTitle>
          <CardDescription>Public records remain available to signed-in users; administrative registries require an authorized role.</CardDescription>
        </CardHeader>
        <CardContent>
          {tab === "knowledge" ? knowledgeTab : adminError !== null ? (
            isForbidden(adminError) ? (
              <EmptyState title="Administrator access required" description="Pricing source and dataset registries are restricted to administrators. You can still view available knowledge documents." primaryAction={{ label: "View knowledge documents", onClick: () => setTab("knowledge") }} className="min-h-40" />
            ) : <ErrorBanner error={adminError} onRetry={() => void loadData()} />
          ) : loadingAdmin ? <TableSkeleton rows={5} columns={5} /> : tab === "sources" ? (
            sources.length === 0 ? <EmptyState title="No pricing sources recorded" description="The registry has no pricing source entries." className="min-h-40" /> : (
              <div className="overflow-x-auto"><table className="w-full text-left text-sm">
                <thead><tr className="border-b text-xs uppercase text-muted-foreground"><th className="py-2 pr-3">Name</th><th className="py-2 pr-3">Type</th><th className="py-2 pr-3">Region / Currency</th><th className="py-2 pr-3">Verification</th><th className="py-2 pr-3">License</th><th className="py-2">Collected</th></tr></thead>
                <tbody className="divide-y">{sources.map((source) => <tr key={source.id}>
                  <td className="py-2.5 pr-3 font-medium">{source.source_url ? <a href={source.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline">{source.name}<ExternalLink className="h-3 w-3" /></a> : source.name}{source.is_demo && <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs">DEMO</span>}</td>
                  <td className="py-2.5 pr-3 text-xs">{source.source_type}</td>
                  <td className="py-2.5 pr-3 text-xs">{source.region} · {source.currency}</td>
                  <td className="py-2.5 pr-3 text-xs uppercase">{source.verification_status}</td>
                  <td className="py-2.5 pr-3 text-xs">{source.license || "Not provided"}</td>
                  <td className="py-2.5 text-xs text-muted-foreground">{source.collection_date}</td>
                </tr>)}</tbody>
              </table></div>
            )
          ) : datasets.length === 0 ? <EmptyState title="No datasets registered" description="Datasets are cataloged when imports create registry records." className="min-h-40" /> : (
            <div className="overflow-x-auto"><table className="w-full text-left text-sm">
              <thead><tr className="border-b text-xs uppercase text-muted-foreground"><th className="py-2 pr-3">Dataset</th><th className="py-2 pr-3">Type</th><th className="py-2 pr-3">Region / Currency</th><th className="py-2 pr-3">Records</th><th className="py-2 pr-3">Quality</th><th className="py-2">Collected</th></tr></thead>
              <tbody className="divide-y">{datasets.map((dataset) => <tr key={dataset.id}>
                <td className="py-2.5 pr-3 font-medium">{dataset.name}{dataset.is_demo && <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs">DEMO</span>}</td>
                <td className="py-2.5 pr-3 text-xs">{dataset.dataset_type}</td>
                <td className="py-2.5 pr-3 text-xs">{dataset.region} · {dataset.currency}</td>
                <td className="py-2.5 pr-3">{dataset.record_count}</td>
                <td className="py-2.5 pr-3 text-xs uppercase">{dataset.data_quality_status} · {dataset.verification_status}</td>
                <td className="py-2.5 text-xs text-muted-foreground">{dataset.collection_date}</td>
              </tr>)}</tbody>
            </table></div>
          )}
        </CardContent>
      </Card>

      <p className="text-xs text-muted-foreground">
        Admin actions and knowledge document ingestion are available in <Link className="underline" href="/admin">Admin</Link> and <Link className="underline" href="/admin/knowledge">Admin Knowledge</Link> for authorized users.
      </p>
    </div>
  );
}
