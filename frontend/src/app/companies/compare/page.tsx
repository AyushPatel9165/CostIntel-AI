"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import { compareCompanies } from "@/lib/api";
import type { CompanyDetail } from "@/types/company";

function CompareContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [companies, setCompanies] = useState<CompanyDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const [selectionError, setSelectionError] = useState<string | null>(null);

  useEffect(() => {
    const ids = Array.from(new Set((searchParams.get("ids") || "").split(",").filter(Boolean))).slice(0, 5);
    if (ids.length < 2) {
      setSelectionError("Select 2 to 5 companies from Discovery to compare.");
      setLoading(false);
      return;
    }
    setSelectionError(null);
    setError(null);
    compareCompanies(ids)
      .then(setCompanies)
      .catch((err) => setError(err instanceof Error ? err.message : "Comparison failed"))
      .finally(() => setLoading(false));
  }, [router, searchParams]);

  if (loading) {
    return <div className="mx-auto max-w-6xl space-y-6 px-6 py-8"><TableSkeleton rows={8} columns={4} /></div>;
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-6xl space-y-6 px-6">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/companies">
              <ArrowLeft className="h-4 w-4" />
              Back to Discovery
            </Link>
          </Button>
          <h1 className="text-xl font-semibold text-slate-900">Side-by-Side Company Comparison</h1>
        </div>

        {error !== null && <ErrorBanner error={error} />}
        {selectionError && <p role="alert" className="rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">{selectionError}</p>}

        {companies.length >= 2 && (
          <Card>
            <CardHeader>
              <CardTitle>Comparison Matrix ({companies.length} companies)</CardTitle>
              <CardDescription>
                Compare returned public profile data and provenance. Missing values are shown as unavailable, not inferred.
              </CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-4">Dimension</th>
                    {companies.map((c) => (
                      <th key={c.id} className="py-2 pr-4">
                        {c.name} {c.is_demo ? "(DEMO)" : ""}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y">
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Explainable Score / Coverage</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        <strong>{c.overall_score}/100</strong> ({c.data_coverage_pct}% coverage)
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Verification Status</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        {c.verification_status === "verified" ? "Verified" : `Unverified (${c.verification_status})`}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Category & Specialization</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        {c.company_category}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Tech Capabilities</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4 text-xs">
                        {c.technology_specialization.join(", ") || "Unavailable"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Portfolio & Case Studies</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        {c.portfolio.length} item(s)
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Delivery & Support Model</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4 text-xs">
                        {c.delivery_model || "Unavailable"} / {c.support_model || "Unavailable"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Location</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        {c.city ? `${c.city}, ${c.country}` : c.country}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Experience / Team Size</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        {c.years_experience ?? "Unavailable"} years · {c.public_team_size || "Team size unavailable"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Services</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4 text-xs">
                        {c.services.map((service) => `${service.service_name} (${service.provenance_status})`).join(", ") || "Unavailable"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Reviews</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4 text-xs">
                        {c.reviews.length > 0
                          ? c.reviews.map((r) => `${r.platform}: ${r.rating}/5 (${r.review_count})`).join("; ")
                          : "Unavailable"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Certifications</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4 text-xs">
                        {c.certifications.map((cert) => cert.name).join(", ") || "Unavailable"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Public Pricing</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        {c.public_pricing_min == null && c.public_pricing_max == null
                          ? "Unavailable"
                          : `${c.public_pricing_currency || ""} ${c.public_pricing_min ?? "—"} – ${c.public_pricing_max ?? "—"}`}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium">Profile</td>
                    {companies.map((c) => (
                      <td key={c.id} className="py-2.5 pr-4">
                        <Link className="underline" href={`/companies/${c.id}`}>Open details</Link>
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </CardContent>
          </Card>
        )}
        {error === null && companies.length < 2 && !selectionError && (
          <EmptyState title="Choose companies to compare" description="Select between 2 and 5 companies in discovery to see a side-by-side comparison." primaryAction={{ label: "Back to discovery", onClick: () => router.push("/companies") }} />
        )}
        {companies.length >= 2 && (
          <Card>
            <CardHeader>
              <CardTitle>Explainable factor contributions</CardTitle>
              <CardDescription>Each factor retains its known/unknown status and returned explanation for each company.</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead><tr className="border-b text-xs uppercase text-muted-foreground"><th className="py-2 pr-3">Factor</th>{companies.map((company) => <th key={company.id} className="py-2 pr-3">{company.name}</th>)}</tr></thead>
                <tbody className="divide-y">
                  {Array.from(new Set(companies.flatMap((company) => company.factor_contributions.map((factor) => factor.factor)))).map((factorName) => (
                    <tr key={factorName}>
                      <td className="py-2 pr-3 font-medium">{factorName}</td>
                      {companies.map((company) => {
                        const factor = company.factor_contributions.find((item) => item.factor === factorName);
                        return (
                          <td key={company.id} className="py-2 pr-3 text-xs">
                            {!factor ? "Not returned" : factor.status === "unknown"
                              ? <span className="text-muted-foreground">Unknown · excluded from score</span>
                              : <span>{factor.contribution} contribution · {factor.explanation}</span>}
                          </td>
                        );
                      })}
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

export default function CompanyComparePage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
          Loading comparison...
        </div>
      }
    >
      <CompareContent />
    </Suspense>
  );
}
