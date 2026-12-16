"use client";

import { ErrorBanner } from "@/components/ui/states";

export default function ErrorPage({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto max-w-3xl px-6 py-16">
      <ErrorBanner error={error} onRetry={reset} />
    </div>
  );
}
