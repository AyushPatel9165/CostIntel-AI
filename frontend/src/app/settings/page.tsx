"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, KeyRound, Save, UserCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  changeMyPassword,
  fetchMe,
  updateMyProfile,
} from "@/lib/api";
import type { User } from "@/types/auth";

const REGIONS = [
  "India",
  "United States",
  "United Kingdom",
  "Europe",
  "UAE",
  "Canada",
  "Australia",
  "Global",
];
const RATE_TYPES = ["employee", "freelancer", "agency", "consulting", "enterprise"];

export default function UserSettingsPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [fullName, setFullName] = useState("");
  const [defaultRegion, setDefaultRegion] = useState("India");
  const [defaultCity, setDefaultCity] = useState("");
  const [defaultRateType, setDefaultRateType] = useState("agency");
  const [llmConsentDefault, setLlmConsentDefault] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const me = await fetchMe();
        setUser(me.user);
        setFullName(me.user.full_name);
        setDefaultRegion(me.user.default_region || "India");
        setDefaultCity(me.user.default_city || "");
        setDefaultRateType(me.user.default_rate_type || "agency");
        setLlmConsentDefault(Boolean(me.user.llm_consent_default));
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load profile");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [router]);

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    setSavingProfile(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await updateMyProfile({
        full_name: fullName,
        default_region: defaultRegion,
        default_city: defaultCity,
        default_rate_type: defaultRateType,
        llm_consent_default: llmConsentDefault,
      });
      setUser(updated);
      setMessage("Profile and estimation preferences saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile");
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    setSavingPassword(true);
    setError(null);
    setMessage(null);
    try {
      await changeMyPassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      setMessage("Password updated and logged in audit trail.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password update failed");
    } finally {
      setSavingPassword(false);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading settings...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-4xl space-y-6 px-6 py-8">
        <div className="flex items-center gap-3">
          <Button variant="outline" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
          <div>
            <h1 className="text-2xl font-semibold text-slate-950">User Settings</h1>
            <p className="text-sm text-slate-600">
              Manage your profile, estimation defaults, LLM consent preference, and password.
            </p>
          </div>
        </div>

        {message && (
          <div className="rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
            {message}
          </div>
        )}
        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <UserCheck className="h-4 w-4 text-slate-700" />
              Profile & Default Estimation Preferences
            </CardTitle>
            <CardDescription>
              Email: {user?.email} · Role: {user?.role}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSaveProfile} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="fullName">Full Name</Label>
                  <Input
                    id="fullName"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="defaultRegion">Default Region</Label>
                  <select
                    id="defaultRegion"
                    value={defaultRegion}
                    onChange={(e) => setDefaultRegion(e.target.value)}
                    className="h-9 w-full rounded-md border border-slate-300 bg-white px-3 text-sm"
                  >
                    {REGIONS.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="defaultCity">Default City (India / Target)</Label>
                  <Input
                    id="defaultCity"
                    value={defaultCity}
                    onChange={(e) => setDefaultCity(e.target.value)}
                    placeholder="e.g. Bengaluru, Mumbai, Pune"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="defaultRateType">Default Rate Type</Label>
                  <select
                    id="defaultRateType"
                    value={defaultRateType}
                    onChange={(e) => setDefaultRateType(e.target.value)}
                    className="h-9 w-full rounded-md border border-slate-300 bg-white px-3 text-sm"
                  >
                    {RATE_TYPES.map((rt) => (
                      <option key={rt} value={rt}>
                        {rt}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <label className="flex items-start gap-2.5 rounded-md border border-slate-200 bg-slate-50 p-3 text-sm">
                <input
                  type="checkbox"
                  checked={llmConsentDefault}
                  onChange={(e) => setLlmConsentDefault(e.target.checked)}
                  className="mt-1"
                />
                <span>
                  <span className="font-medium text-slate-900">
                    Default LLM Free-Tier Consent
                  </span>
                  <span className="block text-xs text-slate-600">
                    When enabled, defaults to allowing free-tier LLM structuring for non-sensitive
                    prompts. Cost numbers remain 100% deterministic.
                  </span>
                </span>
              </label>

              <Button type="submit" disabled={savingProfile}>
                <Save className="h-4 w-4" />
                {savingProfile ? "Saving..." : "Save Preferences"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <KeyRound className="h-4 w-4 text-slate-700" />
              Change Password
            </CardTitle>
            <CardDescription>
              Password changes require your current password and are recorded in the audit log.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleChangePassword} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="currentPassword">Current Password</Label>
                  <Input
                    id="currentPassword"
                    type="password"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="newPassword">New Password (min 8 chars)</Label>
                  <Input
                    id="newPassword"
                    type="password"
                    minLength={8}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                  />
                </div>
              </div>
              <Button type="submit" variant="outline" disabled={savingPassword}>
                {savingPassword ? "Updating..." : "Update Password"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
