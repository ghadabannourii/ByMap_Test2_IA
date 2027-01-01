import { Skeleton } from "@/components/ui/skeleton";
export function PageSkeleton() {
  return (
    <div role="status" aria-label="Chargement de votre espace" className="space-y-6">
      <div className="space-y-3">
        <Skeleton className="h-8 w-2/3 bg-sand" />
        <Skeleton className="h-3 w-1/2 bg-sand" />
      </div>
      <Skeleton className="h-64 w-full rounded-2xl bg-sand/60" />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {[1, 2, 3, 4].map((n) => (
          <Skeleton key={n} className="h-32 rounded-xl bg-sand/60" />
        ))}
      </div>
      <Skeleton className="h-80 w-full rounded-xl bg-sand/60" />
      <span className="sr-only">Chargement…</span>
    </div>
  );
}
