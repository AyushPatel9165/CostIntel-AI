"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  fetchDatasets,
  fetchKnowledgeDocuments,
  fetchPricingSources,
} from "@/lib/api";
import type { KnowledgeDocumentItem } from "@/types/knowledge";
import type { DatasetInventoryRecord, PricingSource } from "@/types/pricing";

export default function DataSourceExplorerPage() {
  const router = useRouter();
  const [tab, setTab] = useState<"knowledge" | "sources" | "datasets">("knowledge");
  const [docs, setDocs] = useState<KnowledgeDocumentItem[]>([]);
  const [sources, setSources] = useState<PricingSource[]>([]);
  const [datasets, setDatasets] = useState<DatasetInventoryRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetchKnowledgeDocuments(),
      fetchPricingSources(),
      fetchDatasets(),
    ])
      .then(([k, s, d]) => {
        setDocs(k);
        setSources(s);
        setDatasets(d);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load data sources");
      })
      .finally(() => setLoading(false));
  }, [router]);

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
              <h1 className="text-xl font-semibold text-slate-900">Data Source Explorer</h1>
              <p className="text-xs text-slate-500">
                Inspect verification status, licenses, and freshness across knowledge documents, pricing sources, and datasets.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant={tab === "knowledge" ? "default" : "outline"}
              onClick={() => setTab("knowledge")}
            >
              Knowledge Documents ({docs.length})
            </Button>
            <Button
              size="sm"
              variant={tab === "sources" ? "default" : "outline"}
              onClick={() => setTab("sources")}
            >
              Pricing Sources ({sources.length})
            </Button>
            <Button
              size="sm"
              variant={tab === "datasets" ? "default" : "outline"}
              onClick={() => setTab("datasets")}
            >
              Datasets ({datasets.length})
            </Button>
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="capitalize">{tab} Registry</CardTitle>
            <CardDescription>
              Every record carries source provenance, verification status, and last-updated date.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {error && (
              <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
                {error}
              </div>
            )}
            {loading ? (
              <p className="text-sm text-slate-500">Loading...</p>
            ) : tab === "knowledge" ? (
              docs.length === 0 ? (
                <p className="text-sm text-slate-500">No knowledge documents registered yet.</p>
              ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Title</th>
                    <th className="py-2 pr-3">Publisher / License</th>
                    <th className="py-2 pr-3">Verification</th>
                    <th className="py-2 pr-3">Last Updated</th>
                    <th className="py-2">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {docs.map((d) => (
                    <tr key={d.id}>
                      <td className="py-2.5 pr-3 font-medium">
                        {d.title}{" "}
                        {d.is_demo && (
                          <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-800">
                            DEMO
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 pr-3 text-xs text-slate-600">
                        {d.publisher} ({d.license})
                      </td>
                      <td className="py-2.5 pr-3 text-xs uppercase">{d.verification_status}</td>
                      <td className="py-2.5 pr-3 text-xs text-slate-500">{d.retrieved_at}</td>
                      <td className="py-2.5 text-xs">
                        <a
                          href={d.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 underline"
                        >
                          Link <ExternalLink className="h-3 w-3" />
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              )
            ) : tab === "sources" ? (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Name</th>
                    <th className="py-2 pr-3">Region / Currency</th>
                    <th className="py-2 pr-3">Verification</th>
                    <th className="py-2">Collected</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {sources.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2 pr-3 font-medium">{s.name}</td>
                      <td className="py-2 pr-3 text-xs text-slate-600">
                        {s.region} ({s.currency})
                      </td>
                      <td className="py-2 pr-3 text-xs uppercase">
                        {s.is_demo ? "DEMO" : s.verification_status}
                      </td>
                      <td className="py-2 text-xs text-slate-500">{s.collection_date}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Dataset</th>
                    <th className="py-2 pr-3">Type</th>
                    <th className="py-2 pr-3">Records</th>
                    <th className="py-2">Collected</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {datasets.map((ds) => (
                    <tr key={ds.id}>
                      <td className="py-2 pr-3 font-medium">{ds.name}</td>
                      <td className="py-2 pr-3 text-xs">{ds.dataset_type}</td>
                      <td className="py-2 pr-3">{ds.record_count}</td>
                      <td className="py-2 text-xs text-slate-500">{ds.collection_date}</td>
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
