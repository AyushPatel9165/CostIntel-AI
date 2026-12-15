"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { compareCompanies, getStoredToken } from "@/lib/api";
import type { CompanyDetail } from "@/types/company";

function CompareContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [companies, setCompanies] = useState<CompanyDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }
    const ids = (searchParams.get("ids") || "").split(",").filter(Boolean);
    if (ids.length < 2) {
      setError("Select 2 to 5 companies from Discovery to compare.");
      setLoading(false);
      return;
    }
    compareCompanies(ids)
      .then(setCompanies)
      .catch((err) => setError(err instanceof Error ? err.message : "Comparison failed"))
      .finally(() => setLoading(false));
  }, [router, searchParams]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Comparing companies...
      </div>
    );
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

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {companies.length >= 2 && (
          <Card>
            <CardHeader>
              <CardTitle>Comparison Matrix ({companies.length} companies)</CardTitle>
              <CardDescription>
                Ranked by explainable capability & provenance score—never solely by lowest price.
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
