import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CostIntel AI — Independent IT Project Cost Intelligence",
  description:
    "Deterministic, explainable bottom-up IT project cost estimation and vendor quotation analysis.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-background font-sans text-foreground">{children}</body>
    </html>
  );
}
