import { getRouteApi, Link } from "@tanstack/react-router";
import {
  ArrowLeft,
  Pencil,
  Clock3,
  CheckCircle2,
  MapPin,
  Store,
  Sparkles,
  ShieldCheck,
} from "lucide-react";
import { useOffers } from "../services/provider";
import { PageHeading, StatusBadge, EmptyState, formatDate } from "@/components/shared/common";
import { PublicationPanel } from "../components/publications";
import { Button } from "@/components/ui/button";
const route = getRouteApi("/offers/$id");
export function OfferDetails() {
  const { id } = route.useParams();
  const { offers } = useOffers();
  const record = offers.find((o) => o.id === id);
  if (!record)
    return (
      <EmptyState
        title="Cette offre est introuvable"
        description="Elle n’existe pas dans cette session de démonstration. Les nouvelles offres sont réinitialisées au rechargement."
        action={
          <Button asChild>
            <Link to="/offers">Retour à mes offres</Link>
          </Button>
        }
      />
    );
  return (
    <div className="page-enter">
      <Link
        to="/offers"
        className="mb-5 inline-flex items-center gap-1.5 text-[11px] text-muted-foreground hover:text-primary"
      >
        <ArrowLeft size={13} />
        Mes offres
      </Link>
      <PageHeading
        title={record.offer.title}
        description={`Créée le ${formatDate(record.created_at)} · Mise à jour le ${formatDate(record.updated_at)}`}
        aside={
          <div className="flex items-center gap-3">
            <StatusBadge status={record.status} />
            <Button asChild className="text-xs">
              <Link to="/offers/$id/review" params={{ id }}>
                <Pencil />
                Relire et modifier
              </Link>
            </Button>
          </div>
        }
      />
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_280px]">
        <div className="space-y-6">
          <section className="panel p-6">
            <h2 className="mb-5 text-base font-bold">L’offre en un coup d’œil</h2>
            <div className="mb-5 flex flex-wrap items-center gap-4 rounded-lg bg-secondary p-4 text-xs">
              <span className="flex items-center gap-2">
                <Store size={15} className="text-primary" />
                {record.business.business_name}
              </span>
              <span className="flex items-center gap-2 text-muted-foreground">
                <MapPin size={14} />
                {record.business.city}
              </span>
              <span className="text-muted-foreground">{record.business.category}</span>
            </div>
            <dl className="grid gap-5 sm:grid-cols-2">
              {[
                ["Produits", record.offer.products.join(", ")],
                ["Prix", record.offer.price === null ? "" : `${record.offer.price} TND`],
                ["Avantage", record.offer.discount ?? "Non applicable"],
                [
                  "Période",
                  `${record.offer.start_date ?? "À compléter"} → ${record.offer.end_date ?? "À compléter"}`,
                ],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt className="mb-1.5 text-[10px] uppercase tracking-wider text-muted-foreground">
                    {label}
                  </dt>
                  <dd className={`text-sm ${value ? "" : "text-warning-text"}`}>
                    {value || "À compléter"}
                  </dd>
                </div>
              ))}
            </dl>
            <div className="mt-6 border-t pt-5">
              <h3 className="mb-2 text-xs font-semibold">Conditions de l’offre</h3>
              {record.offer.conditions.length ? (
                <ul className="space-y-2 text-xs leading-relaxed text-muted-foreground">
                  {record.offer.conditions.map((c, i) => (
                    <li key={i}>• {c}</li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-warning-text">À compléter</p>
              )}
            </div>
          </section>
          <PublicationPanel
            publications={record.publications}
            business={record.business.business_name}
            category={record.business.category}
            city={record.business.city}
          />
        </div>
        <aside className="space-y-5">
          <section className="panel p-5">
            <h2 className="mb-4 text-sm font-bold">Le parcours de votre offre</h2>
            <div className="space-y-5">
              {record.history.map((event, i) => (
                <div key={`${event.date}-${i}`} className="relative flex gap-3">
                  {i !== record.history.length - 1 && (
                    <span className="absolute left-[13px] top-7 h-full w-px bg-border" />
                  )}
                  <span className="relative flex size-7 shrink-0 items-center justify-center rounded-full bg-mint text-primary">
                    {event.label.includes("validée") ? (
                      <CheckCircle2 size={13} />
                    ) : event.label.includes("modifiée") ? (
                      <Pencil size={12} />
                    ) : (
                      <Sparkles size={13} />
                    )}
                  </span>
                  <div>
                    <p className="text-xs font-medium">{event.label}</p>
                    <p className="mt-1 text-[10px] text-muted-foreground">
                      {formatDate(event.date)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>
          <section className="rounded-xl border border-sage/30 bg-mint/60 p-5">
            <ShieldCheck size={23} className="mb-3 text-primary" />
            <h3 className="text-xs font-semibold">Votre validation, votre choix.</h3>
            <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
              Une offre validée est approuvée par vous. Elle n’est pas publiée sur ByMap ou sur un
              autre service.
            </p>
          </section>
        </aside>
      </div>
    </div>
  );
}
