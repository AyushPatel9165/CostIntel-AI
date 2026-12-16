import type { ReactNode } from "react";
import { AlertCircle, Inbox, RefreshCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function CardGridSkeleton({ cards = 6 }: { cards?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true">
      {Array.from({ length: cards }).map((_, index) => (
        <div key={index} className="h-36 animate-pulse rounded-lg border border-border bg-card p-5">
          <div className="h-4 w-1/3 rounded bg-muted" />
          <div className="mt-5 h-7 w-2/3 rounded bg-muted" />
          <div className="mt-4 h-3 w-full rounded bg-muted" />
        </div>
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 8, columns = 5 }: { rows?: number; columns?: number }) {
  return (
    <div className="w-full overflow-hidden rounded-lg border border-border bg-card" aria-busy="true">
      <div className="grid border-b border-border bg-muted/60 p-3" style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}>
        {Array.from({ length: columns }).map((_, index) => (
          <div key={index} className="mx-2 h-3 animate-pulse rounded bg-muted" />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, row) => (
        <div key={row} className="grid border-b border-border p-4 last:border-0" style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}>
          {Array.from({ length: columns }).map((_, column) => (
            <div key={column} className="mx-2 h-3 animate-pulse rounded bg-muted" />
          ))}
        </div>
      ))}
    </div>
  );
}

export function ChartSkeleton({ height = 280 }: { height?: number }) {
  return (
    <div className="rounded-lg border border-border bg-card p-5" aria-busy="true">
      <div className="h-5 w-40 animate-pulse rounded bg-muted" />
      <div className="mt-5 flex items-end gap-3" style={{ height }}>
        {[55, 78, 42, 88, 68, 95, 61, 74].map((value, index) => (
          <div key={index} className="flex-1 animate-pulse rounded-t bg-muted" style={{ height: `${value}%` }} />
        ))}
      </div>
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  description: string;
  icon?: ReactNode;
  primaryAction?: { label: string; onClick: () => void };
  secondaryAction?: { label: string; onClick: () => void };
  className?: string;
}

export function EmptyState({
  title,
  description,
  icon,
  primaryAction,
  secondaryAction,
  className,
}: EmptyStateProps) {
  return (
    <div className={cn("flex min-h-64 flex-col items-center justify-center rounded-lg border border-border bg-card px-6 py-10 text-center", className)}>
      <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-full bg-muted text-muted-foreground">
        {icon || <Inbox className="h-5 w-5" />}
      </div>
      <h2 className="text-base font-semibold">{title}</h2>
      <p className="mt-2 max-w-md text-sm text-muted-foreground">{description}</p>
      {(primaryAction || secondaryAction) && (
        <div className="mt-5 flex flex-wrap justify-center gap-2">
          {secondaryAction && (
            <Button type="button" variant="outline" onClick={secondaryAction.onClick}>
              {secondaryAction.label}
            </Button>
          )}
          {primaryAction && (
            <Button type="button" onClick={primaryAction.onClick}>
              {primaryAction.label}
            </Button>
          )}
        </div>
      )}
    </div>
  );
}

export type AlertStatus = "error" | "warning" | "info" | "success";

export function InlineAlert({
  status = "error",
  title,
  children,
  onRetry,
  retryLabel = "Retry",
  className,
}: {
  status?: AlertStatus;
  title?: string;
  children: ReactNode;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}) {
  const styles: Record<AlertStatus, string> = {
    error: "border-red-200 bg-red-50 text-red-800",
    warning: "border-amber-200 bg-amber-50 text-amber-900",
    info: "border-blue-200 bg-blue-50 text-blue-900",
    success: "border-emerald-200 bg-emerald-50 text-emerald-900",
  };

  return (
    <div role="alert" className={cn("flex items-start justify-between gap-4 rounded-md border px-4 py-3", styles[status], className)}>
      <div className="flex min-w-0 gap-3">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
        <div className="min-w-0">
          {title && <div className="text-sm font-semibold">{title}</div>}
          <div className="text-sm">{children}</div>
        </div>
      </div>
      {onRetry && (
        <Button type="button" variant="outline" size="sm" onClick={onRetry} className="shrink-0">
          <RefreshCcw className="h-3.5 w-3.5" />
          {retryLabel}
        </Button>
      )}
    </div>
  );
}

export function ErrorBanner({
  error,
  onRetry,
  className,
}: {
  error: unknown;
  onRetry?: () => void;
  className?: string;
}) {
  const statusValue =
    typeof error === "object" && error !== null && "status" in error
      ? Number((error as { status?: unknown }).status)
      : typeof error === "object" && error !== null && "statusCode" in error
        ? Number((error as { statusCode?: unknown }).statusCode)
        : undefined;
  const rawMessage = error instanceof Error ? error.message : "";
  const messageStatus = rawMessage.match(/request failed\s*\((\d{3})\)/i);
  const status =
    statusValue !== undefined && Number.isFinite(statusValue)
      ? statusValue
      : messageStatus
        ? Number(messageStatus[1])
        : undefined;

  let title = "Something went wrong";
  let friendlyMessage = "We could not complete that request. Please try again.";

  if (status === 401) {
    title = "Session expired";
    friendlyMessage = "Sign in again to continue.";
  } else if (status === 403) {
    title = "Access denied";
    friendlyMessage = "Your account does not have permission to perform this action.";
  } else if (status === 404) {
    title = "Not found";
    friendlyMessage = "The requested information could not be found.";
  } else if (status !== undefined && status >= 500) {
    title = "Service unavailable";
    friendlyMessage = "The server could not complete the request. Please try again.";
  }

  return (
    <InlineAlert title={title} onRetry={onRetry} className={className}>
      {friendlyMessage}
    </InlineAlert>
  );
}
