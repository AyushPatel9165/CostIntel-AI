"use client";

import Link from "next/link";
import { ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/button";

export function UnauthorizedView({
  title = "Access denied",
  description = "Your account does not have permission to view this page.",
}: {
  title?: string;
  description?: string;
}) {
  return (
    <div className="flex min-h-[60vh] items-center justify-center px-6">
      <div className="max-w-md text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-destructive/10 text-destructive">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <h1 className="mt-5 text-xl font-semibold">{title}</h1>
        <p className="mt-2 text-sm text-muted-foreground">{description}</p>
        <div className="mt-5 flex justify-center gap-2">
          <Button type="button" variant="outline" asChild>
            <Link href="/dashboard">Go to dashboard</Link>
          </Button>
          <Button type="button" asChild>
            <Link href="/settings">Account settings</Link>
          </Button>
        </div>
      </div>
    </div>
  );
}
