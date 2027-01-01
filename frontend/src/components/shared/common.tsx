import type { ReactNode } from "react";
import {
  Check,
  Clock3,
  FileText,
  ArrowRight,
  Copy,
  Store,
  SearchX,
  ArrowUpRight,
  Pencil,
  MapPin,
} from "lucide-react";
import { Link } from "@tanstack/react-router";
import { toast } from "sonner";
import type { OfferRecord, OfferStatus } from "@/features/offers/types";
import { statusLabels } from "@/features/offers/types";
import { Button } from "@/components/ui/button";
export function BrandMark({ className = "size-9" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path d="M20 2l4.5 13.5L38 20l-13.5 4.5L20 38l-4.5-13.5L2 20l13.5-4.5z" fill="currentColor" />
      <path
        d="M20 13l1.8 5.2L27 20l-5.2 1.8L20 27l-1.8-5.2L13 20l5.2-1.8z"
        fill="var(--background)"
      />
    </svg>
  );
}
export function StatusBadge({ status }: { status: OfferStatus }) {
  const Icon = status === "approved" ? Check : status === "pending_review" ? Clock3 : FileText;
  return (
    <span
      className={`inline-flex w-fit items-center gap-1.5 whitespace-nowrap rounded-md px-2.5 py-1 text-[10px] font-medium ${status === "approved" ? "bg-mint text-primary" : status === "pending_review" ? "bg-warning-bg text-warning-text" : "bg-secondary text-muted-foreground"}`}
    >
      <Icon size={11} />
      {statusLabels[status]}
    </span>
  );
}
export function PageHeading({
  title,
  description,
  aside,
}: {
  title: string;
  description: string;
  aside?: ReactNode;
}) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-semibold tracking-[-1px] text-forest">{title}</h1>
        <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">{description}</p>
      </div>
      {aside}
    </div>
  );
}
export function SectionTitle({
  children,
  subtitle,
  action,
}: {
  children: ReactNode;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-5 flex items-center justify-between gap-4">
      <div>
        <h2 className="text-lg font-bold tracking-[-.4px]">{children}</h2>
        {subtitle && <p className="mt-1 text-xs text-muted-foreground">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
export function BusinessIcon({ category }: { category: string }) {
  return (
    <div
      className={`flex size-10 shrink-0 items-center justify-center rounded-xl ${category === "Pizzeria" || category === "Restaurant" ? "bg-sand text-terracotta" : "bg-mint text-primary"}`}
    >
      <Store size={18} strokeWidth={1.6} />
    </div>
  );
}
export function formatDate(date: string) {
  return new Intl.DateTimeFormat("fr-TN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "Africa/Tunis",
  }).format(new Date(date));
}
export async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    toast.success("Copié dans le presse-papiers");
  } catch {
    toast.error("La copie est indisponible. Sélectionnez le texte pour le copier.");
  }
}
export function CopyButton({ text, label = "Copier" }: { text: string; label?: string }) {
  return (
    <Button variant="outline" size="sm" onClick={() => void copyText(text)}>
      <Copy size={13} />
      {label}
    </Button>
  );
}
export function EmptyState({
  title = "Aucune offre trouvée",
  description = "Essayez d’autres filtres ou donnez vie à une nouvelle idée.",
  action,
}: {
  title?: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="panel flex flex-col items-center px-5 py-16 text-center">
      <div className="mb-4 rounded-full bg-mint p-5 text-primary">
        <SearchX size={30} />
      </div>
      <h2 className="text-lg font-bold">{title}</h2>
      <p className="mt-2 max-w-sm text-sm text-muted-foreground">{description}</p>
      <div className="mt-5">
        {action ?? (
          <Button asChild>
            <Link to="/create">
              Créer une offre <ArrowRight />
            </Link>
          </Button>
        )}
      </div>
    </div>
  );
}
export function OfferTable({ offers }: { offers: OfferRecord[] }) {
  return (
    <div className="overflow-hidden">
      <div className="hidden grid-cols-[minmax(0,2.2fr)_1fr_.9fr_1fr_96px] gap-3 border-b bg-secondary/60 px-5 py-3 text-[10px] font-medium text-muted-foreground md:grid">
        <span>OFFRE & COMMERCE</span>
        <span>CATÉGORIE</span>
        <span>CRÉATION</span>
        <span>STATUT</span>
        <span className="text-right">ACTIONS</span>
      </div>

      <div className="hidden md:block">
        {offers.map((r) => (
          <div
            key={r.id}
            className="offer-row grid grid-cols-[minmax(0,2.2fr)_1fr_.9fr_1fr_96px] items-center gap-3 border-b px-5 py-[17px] transition-colors last:border-b-0 hover:bg-secondary/70"
          >
            <Link to="/offers/$id" params={{ id: r.id }} className="flex min-w-0 items-center gap-3">
              <BusinessIcon category={r.business.category} />
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold">{r.offer.title}</p>
                <p className="mt-1.5 text-[10px] text-muted-foreground">
                  {r.business.business_name}
                  <span className="mx-1.5">·</span>
                  {r.business.city}
                </p>
              </div>
            </Link>
            <span className="text-[11px] text-muted-foreground">{r.business.category}</span>
            <span className="text-[11px] text-muted-foreground">{formatDate(r.created_at)}</span>
            <StatusBadge status={r.status} />
            <div className="flex items-center justify-end gap-1">
              <Link
                to="/offers/$id/review"
                params={{ id: r.id }}
                aria-label={`Modifier ${r.offer.title}`}
                className="inline-flex size-8 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-mint hover:text-primary"
              >
                <Pencil size={15} />
              </Link>
              <Link
                to="/offers/$id"
                params={{ id: r.id }}
                aria-label={`Voir ${r.offer.title}`}
                className="inline-flex size-8 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-mint hover:text-primary"
              >
                <ArrowUpRight size={17} />
              </Link>
            </div>
          </div>
        ))}
      </div>

      <div className="divide-y md:hidden">
        {offers.map((r) => (
          <article key={r.id} className="bg-card p-4">
            <div className="flex items-start gap-3">
              <BusinessIcon category={r.business.category} />
              <div className="min-w-0 flex-1">
                <div className="flex items-start justify-between gap-3">
                  <Link to="/offers/$id" params={{ id: r.id }} className="min-w-0">
                    <p className="line-clamp-2 text-sm font-semibold leading-snug text-forest">{r.offer.title}</p>
                  </Link>
                  <StatusBadge status={r.status} />
                </div>
                <p className="mt-1.5 text-[11px] text-muted-foreground">
                  {r.business.business_name} <span className="mx-1 text-sage">•</span> {r.business.city}
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-muted-foreground">
                  <span className="rounded-full bg-secondary px-2 py-1">{r.business.category}</span>
                  <span className="flex items-center gap-1">
                    <Clock3 size={11} />
                    {formatDate(r.created_at)}
                  </span>
                </div>
              </div>
            </div>
            <div className="mt-4 flex items-center gap-2">
              <Button asChild variant="outline" size="sm" className="h-9 flex-1 text-[11px]">
                <Link to="/offers/$id" params={{ id: r.id }}>
                  Voir le détail
                  <ArrowUpRight size={14} />
                </Link>
              </Button>
              <Button asChild size="sm" className="h-9 flex-1 text-[11px]">
                <Link to="/offers/$id/review" params={{ id: r.id }}>
                  <Pencil size={14} />
                  Modifier
                </Link>
              </Button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
