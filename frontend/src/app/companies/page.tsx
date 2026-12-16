"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Building2, GitCompare, Search, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import { fetchCompanies } from "@/lib/api";
import type { CompanySummary } from "@/types/company";

const EMPTY_FILTERS = {
  industry: "",
  service: "",
  technology: "",
  country: "",
  city: "",
  size: "",
  certification: "",
  category: "",
  budgetMax: "",
  minExperience: "",
};

type Filters = typeof EMPTY_FILTERS;

export default function CompanyDiscoveryPage() {
  const router = useRouter();
  const [companies, setCompanies] = useState<CompanySummary[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [search, setSearch] = useState("");
  const [includeDemo, setIncludeDemo] = useState(true);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const [selectionNotice, setSelectionNotice] = useState<string | null>(null);

  const load = useCallback(async (nextFilters: Filters, demos: boolean, requestedPage = 1) => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchCompanies({
        industry: nextFilters.industry.trim() || undefined,
        service: nextFilters.service.trim() || undefined,
        technology: nextFilters.technology.trim() || undefined,
        country: nextFilters.country.trim() || undefined,
        city: nextFilters.city.trim() || undefined,
        size: nextFilters.size.trim() || undefined,
        certification: nextFilters.certification.trim() || undefined,
        category: nextFilters.category.trim() || undefined,
        budget_max: nextFilters.budgetMax ? Number(nextFilters.budgetMax) : undefined,
        min_experience: nextFilters.minExperience ? Number(nextFilters.minExperience) : undefined,
        include_demo: demos,
        page: requestedPage,
        page_size: 20,
      });
      setCompanies(result.items);
      setTotal(result.total);
      setPage(result.page);
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(EMPTY_FILTERS, true, 1);
  }, [load]);

  const visibleCompanies = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return companies;
    return companies.filter((company) => [
      company.name,
      company.company_category,
      company.country,
      company.city || "",
      ...company.industry_focus,
      ...company.technology_specialization,
    ].some((value) => value.toLowerCase().includes(query)));
  }, [companies, search]);

  function updateFilter<K extends keyof Filters>(key: K, value: Filters[K]) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function toggleSelect(id: string) {
    setSelectionNotice(null);
    if (selectedIds.includes(id)) {
      setSelectedIds((previous) => previous.filter((selectedId) => selectedId !== id));
      return;
    }
    if (selectedIds.length >= 5) {
      setSelectionNotice("You can compare up to 5 companies. Remove one selection before adding another.");
      return;
    }
    setSelectedIds((previous) => [...previous, id]);
  }

  function clearFilters() {
    setFilters(EMPTY_FILTERS);
    setSearch("");
    setIncludeDemo(true);
    void load(EMPTY_FILTERS, true, 1);
  }

  const fields: Array<{ key: keyof Filters; label: string; placeholder: string; type?: string }> = [
    { key: "industry", label: "Industry", placeholder: "e.g. healthcare, fintech" },
    { key: "service", label: "Service", placeholder: "e.g. custom software" },
    { key: "technology", label: "Technology", placeholder: "e.g. Python, Next.js" },
    { key: "country", label: "Country", placeholder: "e.g. India" },
    { key: "city", label: "City", placeholder: "e.g. Bengaluru" },
    { key: "size", label: "Company size", placeholder: "Use the size label, e.g. 50-200" },
    { key: "certification", label: "Certification", placeholder: "e.g. ISO 27001" },
    { key: "category", label: "Category", placeholder: "e.g. AI/ML" },
    { key: "budgetMax", label: "Maximum budget", placeholder: "Maximum listed starting price", type: "number" },
    { key: "minExperience", label: "Minimum experience (years)", placeholder: "e.g. 5", type: "number" },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button variant="ghost" size="sm" asChild><Link href="/dashboard"><ArrowLeft className="h-4 w-4" />Dashboard</Link></Button>
          <h1 className="mt-2 text-2xl font-semibold">Company discovery</h1>
          <p className="text-sm text-muted-foreground">Explore public company information and its provenance. Search within loaded results or refine using supported filters.</p>
        </div>
        <Button disabled={selectedIds.length < 2} onClick={() => router.push(`/companies/compare?ids=${selectedIds.join(",")}`)}>
          <GitCompare className="h-4 w-4" />
          Compare selected ({selectedIds.length}/5)
        </Button>
      </header>

      {selectionNotice && <div role="status" className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">{selectionNotice}</div>}
      {error !== null && <ErrorBanner error={error} onRetry={() => void load(filters, includeDemo, page)} />}

      <Card>
        <CardHeader>
          <CardTitle>Search and filters</CardTitle>
          <CardDescription>
            Filters are sent to the existing company discovery endpoint. Text search below narrows the returned page locally.
            {` ${total} matching records reported by the API.`}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {fields.map((field) => (
              <div key={field.key} className="space-y-1.5">
                <Label htmlFor={`company-${field.key}`}>{field.label}</Label>
                <Input
                  id={`company-${field.key}`}
                  type={field.type || "text"}
                  min={field.type === "number" ? "0" : undefined}
                  step={field.key === "budgetMax" ? "0.01" : "1"}
                  value={filters[field.key]}
                  onChange={(event) => updateFilter(field.key, event.target.value)}
                  placeholder={field.placeholder}
                />
              </div>
            ))}
            <div className="space-y-1.5">
              <Label htmlFor="company-search">Search loaded companies</Label>
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input id="company-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Company, industry, location..." className="pl-9" />
              </div>
            </div>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={includeDemo} onChange={(event) => setIncludeDemo(event.target.checked)} />
              Include demo records
            </label>
            <div className="flex gap-2">
              <Button variant="outline" type="button" onClick={clearFilters}><X className="h-4 w-4" />Clear filters</Button>
              <Button type="button" onClick={() => void load(filters, includeDemo, 1)} disabled={loading}>
                <Search className="h-4 w-4" />{loading ? "Searching..." : "Apply filters"}
              </Button>
            </div>
          </div>
          <p className="text-xs text-muted-foreground">Selected for comparison: {selectedIds.length} of 5. At least 2 are needed to compare.</p>
        </CardContent>
      </Card>

      {loading ? (
        <TableSkeleton rows={6} columns={4} />
      ) : visibleCompanies.length === 0 ? (
        <EmptyState title={companies.length === 0 ? "No companies found" : "No results match your search"} description={companies.length === 0 ? "Try broadening filters or enabling demo records. Company search data is limited to results returned by the API." : "Try a different search term or clear the local search field."} primaryAction={{ label: "Clear filters", onClick: clearFilters }} />
      ) : (
        <>
          <p className="text-sm text-muted-foreground">Showing {visibleCompanies.length} of {companies.length} loaded companies.</p>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {visibleCompanies.map((company) => {
              const checked = selectedIds.includes(company.id);
              return (
                <Card key={company.id} className={checked ? "min-w-0 border-primary ring-1 ring-primary" : "min-w-0"}>
                  <CardHeader className="pb-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex min-w-0 items-center gap-2">
                        <Building2 className="h-4 w-4 shrink-0 text-muted-foreground" />
                        <CardTitle className="truncate text-base">{company.name}</CardTitle>
                      </div>
                      <input type="checkbox" checked={checked} onChange={() => toggleSelect(company.id)} aria-label={`Select ${company.name} for comparison`} />
                    </div>
                    <CardDescription>{company.company_category} · {company.city ? `${company.city}, ` : ""}{company.country}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    <div className="flex flex-wrap gap-1.5">
                      {company.is_demo && <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-900">DEMO</span>}
                      <span className="rounded bg-muted px-2 py-0.5 text-xs">{company.verification_status}</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 rounded-md bg-muted/50 p-3 text-xs">
                      <span>Score <strong>{company.overall_score}/100</strong></span>
                      <span>Coverage <strong>{company.data_coverage_pct}%</strong></span>
                    </div>
                    <p className="line-clamp-2 text-xs text-muted-foreground">Services: {company.industry_focus.join(", ") || "Not available"}</p>
                    <p className="line-clamp-2 text-xs text-muted-foreground">Technology: {company.technology_specialization.join(", ") || "Not available"}</p>
                    <Button variant="outline" size="sm" className="w-full" asChild><Link href={`/companies/${company.id}`}>View profile and provenance</Link></Button>
                  </CardContent>
                </Card>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
            <p className="text-sm text-muted-foreground">Page {page} of {Math.max(1, Math.ceil(total / 20))} · {total} API results</p>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" disabled={loading || page <= 1} onClick={() => void load(filters, includeDemo, page - 1)}>Previous</Button>
              <Button variant="outline" size="sm" disabled={loading || page >= Math.ceil(total / 20)} onClick={() => void load(filters, includeDemo, page + 1)}>Next</Button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
