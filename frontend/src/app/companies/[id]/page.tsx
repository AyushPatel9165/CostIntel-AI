"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CardGridSkeleton, EmptyState, ErrorBanner } from "@/components/ui/states";
import { fetchCompanyProfile } from "@/lib/api";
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
  const [company, setCompany] = useState<CompanyDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  const loadCompany = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setCompany(await fetchCompanyProfile(params.id));
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    void loadCompany();
  }, [loadCompany]);

  if (loading) {
    return <div className="mx-auto max-w-5xl space-y-6 px-6 py-8"><CardGridSkeleton cards={4} /></div>;
  }

  if (error || !company) {
    return (
      <div className="mx-auto max-w-3xl space-y-4 px-6 py-10">
        <ErrorBanner error={error || new Error("Company not found")} onRetry={() => void loadCompany()} />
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
          <CardContent className="grid gap-4 text-sm md:grid-cols-4">
            <div>
              <div className="text-xs text-slate-500">Team Size</div>
              <div className="font-medium">{company.public_team_size || "Unavailable"}</div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Years of Experience</div>
              <div className="font-medium">{company.years_experience ?? "Unavailable"}</div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Delivery / Support</div>
              <div className="font-medium">
                {company.delivery_model || "Unavailable"} · {company.support_model || "Unavailable"}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Public Pricing</div>
              <div className="font-medium">
                {company.public_pricing_min == null && company.public_pricing_max == null
                  ? "Unavailable"
                  : `${company.public_pricing_currency || ""} ${company.public_pricing_min ?? "—"} – ${company.public_pricing_max ?? "—"}`}
              </div>
              {company.public_pricing_note && <p className="mt-1 text-xs text-slate-500">{company.public_pricing_note}</p>}
            </div>
            <div className="md:col-span-2">
              <div className="text-xs text-slate-500">Industry Focus</div>
              <div className="font-medium">{company.industry_focus.join(", ") || "Unavailable"}</div>
            </div>
            <div className="md:col-span-2">
              <div className="text-xs text-slate-500">Technology Specialization</div>
              <div className="font-medium">{company.technology_specialization.join(", ") || "Unavailable"}</div>
            </div>
            <div className="md:col-span-2">
              <div className="text-xs text-slate-500">Partnerships</div>
              <div className="font-medium">{company.public_partnerships.join(", ") || "Unavailable"}</div>
            </div>
            <div className="md:col-span-2">
              <div className="text-xs text-slate-500">Public Client References</div>
              <div className="font-medium">{company.public_client_references.join(", ") || "Unavailable"}</div>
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
                {company.source_urls.length === 0 && <span className="text-slate-500">No source URLs recorded.</span>}
              </div>
            </div>
            {company.official_website && (
              <div>
                <div className="text-xs text-slate-500">Official Website</div>
                <a href={company.official_website} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline">
                  Visit website <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            )}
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
                    <td className="py-2 pr-3 text-xs uppercase">
                      <span className={fc.status === "known" ? "rounded bg-emerald-100 px-2 py-0.5 text-emerald-800" : "rounded bg-muted px-2 py-0.5 text-muted-foreground"}>
                        {fc.status}
                      </span>
                    </td>
                    <td className="py-2 pr-3 text-right">{(fc.weight * 100).toFixed(0)}%</td>
                    <td className="py-2 pr-3 text-right">
                      {fc.status === "known" && fc.raw_score !== null ? fc.raw_score : "Not available"}
                    </td>
                    <td className="py-2 pr-3 text-right font-medium">
                      {fc.status === "known" ? fc.contribution : "Excluded (unknown)"}
                    </td>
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
                <EmptyState title="No service records" description="No services are available in the company profile data." className="min-h-36" />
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
                    {s.description && <p className="mt-2 text-sm text-slate-700">{s.description}</p>}
                    {s.source_url && <a href={s.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs underline">Provenance source <ExternalLink className="h-3 w-3" /></a>}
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
                <EmptyState title="No portfolio records" description="No public portfolio items are available in the company profile data." className="min-h-36" />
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
                    <p className="mt-2 text-xs text-slate-600">
                      {p.industry ? `${p.industry} · ` : ""}{p.technologies.join(", ") || "Technologies unavailable"}
                    </p>
                    {p.summary && <p className="mt-2 text-sm text-slate-700">{p.summary}</p>}
                    {p.source_url && <a href={p.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs underline">Portfolio source <ExternalLink className="h-3 w-3" /></a>}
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
                <EmptyState title="No review records" description="No third-party review data is available in this profile." className="min-h-36" />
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
                    {r.credibility_note && <p className="mt-2 text-xs text-slate-600">{r.credibility_note}</p>}
                    {r.source_url && <a href={r.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs underline">Review source <ExternalLink className="h-3 w-3" /></a>}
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
                <EmptyState title="No certifications recorded" description="No certification records are available in this profile." className="min-h-36" />
              ) : (
                company.certifications.map((cert) => (
                  <div key={cert.id} className="rounded border p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{cert.name}</span>
                      <ProvenanceBadge status={cert.provenance_status} />
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {cert.issuer || "Issuer unavailable"} · {cert.valid_until ? `Valid until ${cert.valid_until}` : "Expiry unavailable"} · Retrieved {cert.retrieved_at}
                    </div>
                    {cert.source_url && <a href={cert.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs underline">Certification source <ExternalLink className="h-3 w-3" /></a>}
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
        <Card>
          <CardHeader>
            <CardTitle>Field provenance ({Object.keys(company.field_provenance).length} fields)</CardTitle>
            <CardDescription>Source metadata returned for individual fields. Missing provenance is left unasserted.</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {Object.keys(company.field_provenance).length === 0 ? (
              <EmptyState title="No field-level provenance" description="The API did not return per-field provenance records." className="min-h-36" />
            ) : (
              <table className="w-full text-left text-sm">
                <thead><tr className="border-b text-xs uppercase text-slate-500"><th className="py-2 pr-3">Field</th><th className="py-2 pr-3">Status</th><th className="py-2 pr-3">Retrieved</th><th className="py-2">Source</th></tr></thead>
                <tbody className="divide-y">
                  {Object.entries(company.field_provenance).map(([field, provenance]) => (
                    <tr key={field}>
                      <td className="py-2 pr-3 font-medium">{field.replace(/_/g, " ")}</td>
                      <td className="py-2 pr-3"><ProvenanceBadge status={provenance.status} /></td>
                      <td className="py-2 pr-3 text-xs text-slate-500">{provenance.retrieved_at || "Unavailable"}</td>
                      <td className="py-2 text-xs">{provenance.source_url ? <a href={provenance.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline">Open source <ExternalLink className="h-3 w-3" /></a> : "Unavailable"}</td>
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
