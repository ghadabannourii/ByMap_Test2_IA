import { getRouteApi, Link } from "@tanstack/react-router";
import { Search, Plus, SlidersHorizontal, X, ArrowLeft, ArrowRight } from "lucide-react";
import { useOffers } from "../services/provider";
import { categories, cities, statusLabels, type OfferStatus } from "../types";
import { Button } from "@/components/ui/button";
import { EmptyState, OfferTable, PageHeading } from "@/components/shared/common";
import { StyledSelect } from "@/components/shared/form-controls";
const route = getRouteApi("/offers/");
export function MyOffers() {
  const { offers } = useOffers();
  const search = route.useSearch();
  const navigate = route.useNavigate();
  const set = (
    key: "q" | "status" | "category" | "city" | "sort" | "page",
    value: string | number | undefined,
  ) => {
    void navigate({
      search: (previous) => ({
        ...previous,
        page: key === "page" ? (typeof value === "number" ? value : 1) : 1,
        [key]: value || undefined,
      }),
      replace: true,
    });
  };
  const statusTabs: { key: OfferStatus | ""; label: string }[] = [
    { key: "", label: "Toutes les offres" },
    ...((Object.entries(statusLabels) as [OfferStatus, string][]).map(([key, label]) => ({ key, label }))),
  ];
  const results = offers
    .filter(
      (o) =>
        (!search.q ||
          `${o.offer.title} ${o.business.business_name} ${o.business.city}`
            .toLocaleLowerCase("fr")
            .includes(search.q.toLocaleLowerCase("fr"))) &&
        (!search.status || o.status === search.status) &&
        (!search.category || o.business.category === search.category) &&
        (!search.city || o.business.city === search.city),
    )
    .sort((a, b) =>
      search.sort === "Titre A–Z"
        ? a.offer.title.localeCompare(b.offer.title, "fr")
        : search.sort === "Plus anciennes"
          ? a.created_at.localeCompare(b.created_at)
          : b.created_at.localeCompare(a.created_at),
    );
  const totalPages = Math.max(1, Math.ceil(results.length / 6));
  const page = Math.min(Math.max(1, Math.floor(search.page ?? 1)), totalPages);
  const visible = results.slice((page - 1) * 6, page * 6);
  const filtered = Boolean(search.q || search.category || search.city || search.status);
  return (
    <div className="page-enter">
      <PageHeading
        title="Mes offres"
        description="Retrouvez vos idées, suivez leur évolution et faites-les rayonner."
        aside={
          <Button asChild className="h-10 rounded-lg text-xs">
            <Link to="/create">
              <Plus />
              Nouvelle offre
            </Link>
          </Button>
        }
      />
      <div className="mb-6 flex flex-wrap gap-2 border-b pb-4">
        {statusTabs.map((s) => (
          <button
            onClick={() => set("status", s.key || undefined)}
            key={s.key || "all"}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-xs transition-all ${(search.status ?? "") === s.key ? "bg-forest text-primary-foreground shadow-sm" : "bg-card text-muted-foreground hover:bg-mint hover:text-forest"}`}
          >
            {s.label}
            <span
              className={`rounded px-1.5 py-0.5 text-[9px] ${(search.status ?? "") === s.key ? "bg-primary-foreground/15" : "bg-secondary"}`}
            >
              {offers.filter((o) => !s.key || o.status === s.key).length}
            </span>
          </button>
        ))}
      </div>
      <div className="panel mb-5 grid items-center gap-3 p-4 md:grid-cols-[minmax(0,1.4fr)_1fr_1fr_1fr]">
        <div className="relative">
          <Search className="absolute left-3 top-3.5 text-muted-foreground" size={16} />
          <input
            className="field pl-9"
            aria-label="Rechercher mes offres"
            placeholder="Une offre, un commerce…"
            value={search.q ?? ""}
            onChange={(e) => set("q", e.target.value)}
          />
        </div>
        <StyledSelect
          label="Filtrer par catégorie"
          options={categories}
          value={search.category ?? ""}
          onChange={(v) => set("category", v)}
          allowAll
          placeholder="Toutes les catégories"
        />
        <StyledSelect
          label="Filtrer par ville"
          options={cities}
          value={search.city ?? ""}
          onChange={(v) => set("city", v)}
          allowAll
          placeholder="Toutes les villes"
        />
        <StyledSelect
          label="Trier les offres"
          options={["Plus récentes", "Plus anciennes", "Titre A–Z"]}
          value={search.sort ?? "Plus récentes"}
          onChange={(v) => set("sort", v)}
        />
      </div>
      <div className="mb-4 flex items-center justify-between">
        <span className="flex items-center gap-2 text-xs text-muted-foreground">
          <SlidersHorizontal size={14} />
          {results.length} offre{results.length > 1 ? "s" : ""}
        </span>
        {filtered && (
          <button
            onClick={() => void navigate({ search: {} })}
            className="flex items-center gap-1 text-[11px] text-primary"
          >
            <X size={13} />
            Réinitialiser les filtres
          </button>
        )}
      </div>
      {visible.length ? (
        <div className="panel">
          <OfferTable offers={visible} />
          <div className="flex items-center justify-between border-t px-5 py-4 text-[11px] text-muted-foreground">
            <span>
              Page {page} sur {totalPages}
            </span>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => set("page", page - 1)}
                aria-label="Page précédente"
              >
                <ArrowLeft />
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => set("page", page + 1)}
                aria-label="Page suivante"
              >
                <ArrowRight />
              </Button>
            </div>
          </div>
        </div>
      ) : (
        <EmptyState
          action={
            filtered ? (
              <Button variant="outline" onClick={() => void navigate({ search: {} })}>
                Effacer les filtres
              </Button>
            ) : undefined
          }
        />
      )}
      <div className="mt-6 flex items-center gap-2 text-[10px] text-muted-foreground">
        <span className="size-1.5 rounded-full bg-primary" />
        Vos offres sont privées. La validation ne déclenche aucune publication externe.
      </div>
    </div>
  );
}
