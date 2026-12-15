"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Building2, GitCompare, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { fetchCompanies, getStoredToken } from "@/lib/api";
import type { CompanySummary } from "@/types/company";

export default function CompanyDiscoveryPage() {
  const router = useRouter();
  const [companies, setCompanies] = useState<CompanySummary[]>([]);
  const [total, setTotal] = useState(0);
  const [country, setCountry] = useState("");
  const [city, setCity] = useState("");
  const [technology, setTechnology] = useState("");
  const [category, setCategory] = useState("");
  const [includeDemo, setIncludeDemo] = useState(true);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchCompanies({
        country: country || undefined,
        city: city || undefined,
        technology: technology || undefined,
        category: category || undefined,
        include_demo: includeDemo,
      });
      setCompanies(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load companies");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  function toggleSelect(id: string) {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 5) return prev;
      return [...prev, id];
    });
  }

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
              <h1 className="text-xl font-semibold text-slate-900">Company Discovery</h1>
              <p className="text-xs text-slate-500">
                Public company intelligence with provenance tracking and explainable scoring (missing data is not penalized).
              </p>
            </div>
          </div>

          <Button
            size="sm"
            disabled={selectedIds.length < 2}
            onClick={() => router.push(`/companies/compare?ids=${selectedIds.join(",")}`)}
          >
            <GitCompare className="h-4 w-4" />
            Compare Selected ({selectedIds.length}/5)
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Search & Filter ({total})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 md:grid-cols-4">
              <div className="space-y-1.5">
                <Label>Country</Label>
                <Input
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                  placeholder="India, United States..."
                />
              </div>
              <div className="space-y-1.5">
                <Label>City</Label>
                <Input
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  placeholder="Bengaluru, Pune..."
                />
              </div>
              <div className="space-y-1.5">
                <Label>Technology</Label>
                <Input
                  value={technology}
                  onChange={(e) => setTechnology(e.target.value)}
                  placeholder="Python, Next.js, LangGraph..."
                />
              </div>
              <div className="space-y-1.5">
                <Label>Category</Label>
                <Input
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  placeholder="AI/ML Companies..."
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-4">
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={includeDemo}
                  onChange={(e) => setIncludeDemo(e.target.checked)}
                />
                Include DEMO COMPANY placeholder records
              </label>
              <Button size="sm" onClick={load} disabled={loading}>
                <Search className="h-4 w-4" />
                {loading ? "Searching..." : "Filter Companies"}
              </Button>
            </div>
          </CardContent>
        </Card>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {companies.map((c) => {
            const checked = selectedIds.includes(c.id);
            return (
              <Card key={c.id} className={checked ? "border-slate-900 ring-1 ring-slate-900" : ""}>
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Building2 className="h-4 w-4 shrink-0 text-slate-600" />
                      <CardTitle className="text-base">{c.name}</CardTitle>
                    </div>
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleSelect(c.id)}
                      aria-label={`Select ${c.name} for comparison`}
                    />
                  </div>
                  <CardDescription>
                    {c.company_category} · {c.city ? `${c.city}, ${c.country}` : c.country}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <div className="flex flex-wrap gap-1.5">
                    {c.is_demo && (
                      <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                        DEMO
                      </span>
                    )}
                    <span
                      className={`rounded px-2 py-0.5 font-medium ${
                        c.verification_status === "verified"
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {c.verification_status === "verified"
                        ? "Verified"
                        : `Unverified (${c.verification_status})`}
                    </span>
                  </div>

                  <div className="flex justify-between rounded bg-slate-50 px-2.5 py-2 text-slate-700">
                    <span>
                      Score: <strong>{c.overall_score}</strong>/100
                    </span>
                    <span>
                      Coverage: <strong>{c.data_coverage_pct}%</strong>
                    </span>
                  </div>

                  <div className="text-slate-600">
                    Tech: {c.technology_specialization.slice(0, 4).join(", ") || "Unavailable"}
                  </div>

                  <Button variant="outline" size="sm" className="w-full" asChild>
                    <Link href={`/companies/${c.id}`}>View Profile & Provenance</Link>
                  </Button>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
}
