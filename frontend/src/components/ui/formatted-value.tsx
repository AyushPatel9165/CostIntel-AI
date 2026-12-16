import { cn } from "@/lib/utils";

export const SUPPORTED_CURRENCIES = [
  "INR",
  "USD",
  "GBP",
  "EUR",
  "AED",
  "CAD",
  "AUD",
] as const;

export type SupportedCurrency = (typeof SUPPORTED_CURRENCIES)[number];

const CURRENCY_LOCALES: Record<string, string> = {
  INR: "en-IN",
  USD: "en-US",
  GBP: "en-GB",
  EUR: "en-IE",
  AED: "en-AE",
  CAD: "en-CA",
  AUD: "en-AU",
};

function assertFiniteNumber(value: number | string): number {
  if (typeof value === "string" && value.trim() === "") {
    throw new TypeError("A numeric value is required.");
  }

  const parsed = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(parsed)) {
    throw new TypeError("The value must be a finite number.");
  }
  return parsed;
}

export function formatCurrency(
  amount: number | string,
  currency: string,
): string {
  const locale = CURRENCY_LOCALES[currency] || "en-US";
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(assertFiniteNumber(amount));
}

export function formatNumber(value: number | string, locale = "en-US"): string {
  return new Intl.NumberFormat(locale, {
    maximumFractionDigits: 2,
  }).format(assertFiniteNumber(value));
}

export function CurrencyValue({
  amount,
  currency,
  className,
}: {
  amount: number | string;
  currency: string;
  className?: string;
}) {
  return (
    <span className={cn("tabular-nums", className)}>
      {formatCurrency(amount, currency)}
    </span>
  );
}

export function NumericValue({
  value,
  locale,
  className,
}: {
  value: number | string;
  locale?: string;
  className?: string;
}) {
  return (
    <span className={cn("tabular-nums", className)}>
      {formatNumber(value, locale)}
    </span>
  );
}
