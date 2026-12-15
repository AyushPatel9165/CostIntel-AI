"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchCompanyProfile, getStoredToken } from "@/lib/api";
import type { CompanyDetail } from "@/types/company";

function ProvenanceBadge({ status }: { status: string }) {
  return (
    <span
      className={`rounded px-2 py-0.5 text-xs font-medium ${
        status === "verified"
          ? "bg-emerald-100 text-emerald-800"
          : "bg-slate-100 text-slate-700"
      }`}
    >
      {status === "verified" ? "Verified" : status}
    </span>
  );
}

export default function CompanyProfilePage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [company, setCompany] = useState<CompanyDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }
    fetchCompanyProfile(params.id)
      .then(setCompany)
      .catch((err) => setError(err instanceof Error ? err.message : "Company not found"))
      .finally(() => setLoading(false));
  }, [params.id, router]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading company profile...
      </div>
    );
  }

  if (error || !company) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-slate-50">
        <p className="text-sm text-red-700">{error || "Company not found"}</p>
        <Button variant="outline" asChild>
          <Link href="/companies">Back to Companies</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-5xl space-y-6 px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/companies">
              <ArrowLeft className="h-4 w-4" />
              Back to Discovery
            </Link>
          </Button>
          <div className="flex items-center gap-2">
            {company.is_demo && (
              <span className="rounded bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-800">
                DEMO COMPANY
              </span>
            )}
            <ProvenanceBadge status={company.verification_status} />
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-2xl">{company.name}</CardTitle>
            <CardDescription>
              {company.company_category} · {company.city ? `${company.city}, ` : ""}
              {company.country} · Last verified: {company.last_verified_at || "Not verified"}
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 text-sm md:grid-cols-3">
            <div>
              <div className="text-xs text-slate-500">Team Size</div>
              <div className="font-medium">{company.public_team_size || "Unavailable"}</div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Delivery / Support</div>
              <div className="font-medium">
                {company.delivery_model || "Unavailable"} · {company.support_model || "Unavailable"}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Source URLs</div>
              <div className="flex flex-wrap gap-2">
                {company.source_urls.map((u, i) => (
                  <a
                    key={i}
                    href={u}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs underline"
                  >
                    Source {i + 1}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>
              Explainable Score: {company.overall_score}/100 ({company.data_coverage_pct}% coverage)
            </CardTitle>
            <CardDescription>
              Unknown/missing factors are excluded from the denominator so missing data is never penalized.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-slate-500">
                  <th className="py-2 pr-3">Factor</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3 text-right">Weight</th>
                  <th className="py-2 pr-3 text-right">Raw Score</th>
                  <th className="py-2 pr-3 text-right">Contribution</th>
                  <th className="py-2">Explanation</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {company.factor_contributions.map((fc) => (
                  <tr key={fc.factor}>
                    <td className="py-2 pr-3 font-medium">{fc.factor}</td>
                    <td className="py-2 pr-3 text-xs uppercase">{fc.status}</td>
                    <td className="py-2 pr-3 text-right">{(fc.weight * 100).toFixed(0)}%</td>
                    <td className="py-2 pr-3 text-right">
                      {fc.raw_score !== null ? fc.raw_score : "—"}
                    </td>
                    <td className="py-2 pr-3 text-right font-medium">{fc.contribution}</td>
                    <td className="py-2 text-xs text-slate-600">{fc.explanation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Services ({company.services.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {company.services.length === 0 ? (
                <p className="text-slate-500">Unavailable</p>
              ) : (
                company.services.map((s) => (
                  <div key={s.id} className="rounded border p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{s.service_name}</span>
                      <ProvenanceBadge status={s.provenance_status} />
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {s.category} · Retrieved {s.retrieved_at}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Public Portfolio & Case Studies ({company.portfolio.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {company.portfolio.length === 0 ? (
                <p className="text-slate-500">Unavailable</p>
              ) : (
                company.portfolio.map((p) => (
                  <div key={p.id} className="rounded border p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{p.title}</span>
                      <ProvenanceBadge status={p.provenance_status} />
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {p.item_type} · Retrieved {p.retrieved_at}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Third-Party Reviews ({company.reviews.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {company.reviews.length === 0 ? (
                <p className="text-slate-500">Unavailable</p>
              ) : (
                company.reviews.map((r) => (
                  <div key={r.id} className="rounded border p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">
                        {r.platform}: {r.rating}/5 ({r.review_count} reviews)
                      </span>
                      <ProvenanceBadge status={r.provenance_status} />
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      Date: {r.review_date} · Retrieved: {r.retrieved_at}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Certifications ({company.certifications.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {company.certifications.length === 0 ? (
                <p className="text-slate-500">Unavailable</p>
              ) : (
                company.certifications.map((cert) => (
                  <div key={cert.id} className="rounded border p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{cert.name}</span>
                      <ProvenanceBadge status={cert.provenance_status} />
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {cert.issuer || "Issuer N/A"} · Retrieved {cert.retrieved_at}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
