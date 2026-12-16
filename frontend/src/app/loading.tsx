import { CardGridSkeleton } from "@/components/ui/states";

export default function Loading() {
  return (
    <div className="mx-auto max-w-7xl px-6 py-8">
      <div className="mb-6 h-8 w-56 animate-pulse rounded bg-muted" />
      <CardGridSkeleton />
    </div>
  );
}
