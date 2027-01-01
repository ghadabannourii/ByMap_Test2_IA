import { useState } from "react";
import { motion } from "framer-motion";
import { getRouteApi, Link } from "@tanstack/react-router";
import {
  ArrowLeft,
  Check,
  AlertTriangle,
  Sparkles,
  Plus,
  X,
  Save,
  ShieldCheck,
  ChevronDown,
  Code2,
  CheckCircle2,
  Info,
  LoaderCircle,
} from "lucide-react";
import { toast } from "sonner";
import { useOffers } from "../services/provider";
import { analyzeOffer, canApprove } from "../services/generation";
import type { GeneratedOffer, OfferRecord, Publications } from "../types";
import { PageHeading, StatusBadge, EmptyState, CopyButton } from "@/components/shared/common";
import { FieldLabel } from "@/components/shared/form-controls";
import { PublicationPanel } from "../components/publications";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
const route = getRouteApi("/offers/$id_/review");
export function OfferReview() {
  const { id } = route.useParams();
  const { offers } = useOffers();
  const record = offers.find((o) => o.id === id);
  if (!record)
    return (
      <EmptyState
        title="Cette offre est introuvable"
        description="Les nouvelles offres de cette démonstration sont réinitialisées au rechargement."
        action={
          <Button asChild>
            <Link to="/offers">Mes offres</Link>
          </Button>
        }
      />
    );
  return <ReviewEditor key={record.id} record={record} />;
}
function EditableList({
  label,
  values,
  onChange,
  placeholder,
}: {
  label: string;
  values: string[];
  onChange: (values: string[]) => void;
  placeholder: string;
}) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <FieldLabel>{label}</FieldLabel>
        {values.filter((v) => v.trim()).length === 0 && (
          <span className="rounded bg-warning-bg px-2 py-1 text-[9px] text-warning-text">
            À compléter
          </span>
        )}
      </div>
      <div className="space-y-2">
        {values.map((v, i) => (
          <div className="flex gap-2" key={i}>
            <input
              className="field"
              value={v}
              placeholder={placeholder}
              aria-label={`${label} ${i + 1}`}
              onChange={(e) => onChange(values.map((p, j) => (j === i ? e.target.value : p)))}
            />
            <button
              className="shrink-0 rounded-md p-2 text-muted-foreground hover:bg-secondary"
              onClick={() => onChange(values.filter((_, j) => j !== i))}
              aria-label={`Supprimer ${label.toLowerCase()} ${i + 1}`}
            >
              <X size={15} />
            </button>
          </div>
        ))}
      </div>
      <button
        onClick={() => onChange([...values, ""])}
        className="mt-2 inline-flex items-center gap-1 text-[10px] font-medium text-primary"
      >
        <Plus size={13} />
        Ajouter {label === "Produits" ? "un produit" : "une condition"}
      </button>
    </div>
  );
}
function JsonPreview({ data }: { data: unknown }) {
  const [open, setOpen] = useState(false);
  const json = JSON.stringify(data, null, 2);
  return (
    <section className="panel overflow-hidden">
      <button
        className="flex w-full items-center gap-2 p-5 text-left text-xs font-semibold"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <Code2 size={16} className="text-muted-foreground" />
        Voir les données structurées
        <ChevronDown
          size={15}
          className={`ml-auto transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && (
        <div className="page-enter border-t p-4">
          <div className="mb-3 flex items-center justify-between text-xs">
            <span className="text-muted-foreground">JSON · Mise à jour en direct</span>
            <CopyButton text={json} label="Copier le JSON" />
          </div>
          <pre className="max-h-96 overflow-auto rounded-lg bg-forest p-5 font-mono text-[11px] leading-relaxed text-primary-foreground">
            {json.split("\n").map((line, i) => (
              <div key={i}>
                <span className="mr-4 inline-block w-5 select-none text-right text-sage/40">
                  {i + 1}
                </span>
                {line.split(/("(?:[^"\\]|\\.)*"|\bnull\b|\b\d+\b)/g).map((part, j) => (
                  <span
                    key={j}
                    className={
                      part.startsWith('"')
                        ? "text-sage"
                        : part === "null" || /^\d+$/.test(part)
                          ? "text-amber"
                          : ""
                    }
                  >
                    {part}
                  </span>
                ))}
              </div>
            ))}
          </pre>
        </div>
      )}
    </section>
  );
}
function ReviewEditor({ record }: { record: OfferRecord }) {
  const { update, approve } = useOffers();
  const [offer, setOffer] = useState<GeneratedOffer>(structuredClone(record.offer));
  const [publications, setPublications] = useState<Publications>(
    structuredClone(record.publications),
  );
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const analysis = analyzeOffer(offer);
  const complete = Math.round(((6 - analysis.missing_fields.length) / 6) * 100);
  const dirty =
    JSON.stringify(offer) !== JSON.stringify(record.offer) ||
    JSON.stringify(publications) !== JSON.stringify(record.publications);
  const set = <K extends keyof GeneratedOffer>(key: K, value: GeneratedOffer[K]) =>
    setOffer((prev) => ({ ...prev, [key]: value }));
  const cleaned = () => ({
    ...offer,
    title: offer.title.trim(),
    products: offer.products.map((p) => p.trim()).filter(Boolean),
    conditions: offer.conditions.map((c) => c.trim()).filter(Boolean),
  });
  const save = async () => {
    setBusy(true);
    try {
      const next = await update(record.id, { offer: cleaned(), publications });
      setOffer(next.offer);
      setPublications(next.publications);
      toast.success("Vos modifications ont été enregistrées.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Impossible d’enregistrer. Réessayez.");
    } finally {
      setBusy(false);
    }
  };
  const validate = async () => {
    setBusy(true);
    try {
      if (dirty) {
        const next = await update(record.id, { offer: cleaned(), publications });
        setOffer(next.offer);
      }
      await approve(record.id);
      setConfirm(false);
      toast.success("Votre offre est validée ! Aucune publication externe n’a été effectuée.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "La validation a échoué. Réessayez.");
    } finally {
      setBusy(false);
    }
  };
  const missing = (label: string) =>
    analysis.missing_fields.includes(label) ? (
      <span className="ml-2 rounded bg-warning-bg px-2 py-0.5 text-[9px] font-normal text-warning-text">
        À compléter
      </span>
    ) : null;
  return (
    <div className="page-enter">
      <Link
        to="/offers"
        className="mb-5 inline-flex items-center gap-1.5 text-[11px] text-muted-foreground hover:text-primary"
      >
        <ArrowLeft size={13} />
        Retour à mes offres
      </Link>
      <PageHeading
        title={
          record.status === "approved" && !dirty
            ? "Une belle offre, validée !"
            : "Votre offre est prête !"
        }
        description="Relisez votre proposition, apportez vos modifications et validez-la."
        aside={
          <StatusBadge
            status={dirty && record.status === "approved" ? "pending_review" : record.status}
          />
        }
      />
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_280px]">
        <div className="space-y-6">
          <section className="panel p-5 md:p-6">
            <div className="mb-6 flex items-center gap-3">
              <span className="rounded-lg bg-mint p-2.5 text-primary">
                <Sparkles size={18} />
              </span>
              <div>
                <h2 className="text-base font-bold">Votre offre, en détail</h2>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  {record.business.business_name} · {record.business.category} ·{" "}
                  {record.business.city}
                </p>
              </div>
            </div>
            <div className="space-y-5">
              <div>
                <FieldLabel htmlFor="offer-title">Titre de l’offre {missing("Titre")}</FieldLabel>
                <input
                  id="offer-title"
                  className="field"
                  value={offer.title}
                  onChange={(e) => set("title", e.target.value)}
                />
              </div>
              <EditableList
                label="Produits"
                values={offer.products}
                onChange={(v) => set("products", v)}
                placeholder="Nom du produit"
              />
              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <FieldLabel htmlFor="price">Prix (TND) {missing("Prix")}</FieldLabel>
                  <input
                    id="price"
                    type="number"
                    min="0"
                    step="0.001"
                    className={`field ${offer.price === null ? "border-amber/50 bg-warning-bg/20" : ""}`}
                    placeholder="À compléter"
                    value={offer.price ?? ""}
                    onChange={(e) =>
                      set("price", e.target.value === "" ? null : Number(e.target.value))
                    }
                  />
                </div>
                <div>
                  <FieldLabel htmlFor="discount">
                    Réduction ou avantage{" "}
                    <span className="font-normal text-muted-foreground">(facultatif)</span>
                  </FieldLabel>
                  <input
                    id="discount"
                    className="field"
                    value={offer.discount ?? ""}
                    placeholder="Ex. 20 % ou 2 achetées, 1 offerte"
                    onChange={(e) => set("discount", e.target.value || null)}
                  />
                </div>
              </div>
              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <FieldLabel htmlFor="start-date">
                    Date de début {missing("Date de début")}
                  </FieldLabel>
                  <input
                    id="start-date"
                    type="date"
                    className={`field ${!offer.start_date ? "border-amber/50" : ""}`}
                    value={offer.start_date ?? ""}
                    onChange={(e) => set("start_date", e.target.value || null)}
                  />
                </div>
                <div>
                  <FieldLabel htmlFor="end-date">Date de fin {missing("Date de fin")}</FieldLabel>
                  <input
                    id="end-date"
                    type="date"
                    className={`field ${!offer.end_date ? "border-amber/50" : ""}`}
                    value={offer.end_date ?? ""}
                    onChange={(e) => set("end_date", e.target.value || null)}
                  />
                </div>
              </div>
              <EditableList
                label="Conditions"
                values={offer.conditions}
                onChange={(v) => set("conditions", v)}
                placeholder="Ex. Valable en magasin, selon disponibilité"
              />
            </div>
          </section>
          <PublicationPanel
            publications={publications}
            onChange={setPublications}
            business={record.business.business_name}
            city={record.business.city}
            category={record.business.category}
          />
          <section className="panel p-5 md:p-6">
            <h2 className="mb-4 flex items-center gap-2 text-base font-bold">
              <ShieldCheck size={18} className="text-primary" />
              Analyse de votre offre
            </h2>
            <div className="space-y-3">
              {analysis.missing_fields.length > 0 && (
                <div className="flex items-start gap-3 rounded-lg bg-warning-bg/60 p-4">
                  <AlertTriangle size={17} className="mt-0.5 shrink-0 text-warning-text" />
                  <div>
                    <h3 className="text-xs font-semibold text-warning-text">
                      Quelques détails à compléter
                    </h3>
                    <p className="mt-1.5 text-[11px] leading-relaxed text-warning-text">
                      {analysis.missing_fields.join(", ")}. Ces informations n’ont pas été inventées
                      par votre assistant.
                    </p>
                  </div>
                </div>
              )}
              {analysis.warnings.map((w) => (
                <div key={w} className="flex items-start gap-3 rounded-lg bg-terracotta/10 p-4">
                  <AlertTriangle size={17} className="shrink-0 text-terracotta" />
                  <div>
                    <h3 className="text-xs font-semibold">Un point à vérifier</h3>
                    <p className="mt-1.5 text-[11px] leading-relaxed text-muted-foreground">{w}</p>
                  </div>
                </div>
              ))}
              {canApprove(offer) && (
                <div className="flex items-center gap-3 rounded-lg bg-mint p-4 text-primary">
                  <CheckCircle2 size={19} />
                  <p className="text-xs">
                    Tous les détails sont renseignés. Vous pouvez valider votre offre.
                  </p>
                </div>
              )}
              <div className="flex items-start gap-3 rounded-lg bg-secondary p-4">
                <Sparkles size={16} className="mt-0.5 shrink-0 text-primary" />
                <div>
                  <h3 className="text-xs font-semibold">Le petit conseil de votre assistant</h3>
                  <p className="mt-1.5 text-[11px] leading-relaxed text-muted-foreground">
                    Vérifiez que vos publications reflètent bien les prix, dates et conditions que
                    vous avez modifiés. Faites relire les traductions simulées avant de les
                    partager.
                  </p>
                </div>
              </div>
            </div>
          </section>
          <JsonPreview data={{ offer, publications, ...analysis, status: record.status }} />
        </div>
        <aside className="space-y-4 xl:sticky xl:top-6">
          <section className="panel p-5">
            <div className="mb-5 flex items-center gap-2">
              <ShieldCheck size={20} className="text-primary" />
              <h2 className="text-sm font-bold">Le dernier regard</h2>
            </div>
            <div className="mb-2 flex items-end justify-between">
              <span className="text-xs text-muted-foreground">Complétude de l’offre</span>
              <span className="font-heading text-xl font-bold text-primary">{complete} %</span>
            </div>
            <div className="mb-5 h-1.5 rounded-full bg-mint">
              <motion.div
                className="h-full rounded-full bg-primary"
                initial={false}
                animate={{ width: `${complete}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>
            <div className="space-y-3 border-y py-4 text-[11px]">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Informations manquantes</span>
                <span
                  className={analysis.missing_fields.length ? "text-warning-text" : "text-primary"}
                >
                  {analysis.missing_fields.length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Points à vérifier</span>
                <span>{analysis.warnings.length}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Statut actuel</span>
                <StatusBadge status={record.status} />
              </div>
            </div>
            <div className="mt-5 space-y-2.5">
              <Button
                variant="outline"
                className="h-10 w-full text-[11px]"
                disabled={busy || !dirty}
                onClick={() => void save()}
              >
                {busy ? <LoaderCircle className="animate-spin" /> : <Save />}Enregistrer les
                modifications
              </Button>
              <Button
                className="h-10 w-full text-[11px]"
                disabled={busy || !canApprove(offer) || (record.status === "approved" && !dirty)}
                onClick={() => setConfirm(true)}
              >
                <Check />
                {record.status === "approved" && !dirty ? "Offre validée" : "Valider cette offre"}
              </Button>
            </div>
            {dirty && (
              <p className="mt-3 text-center text-[10px] text-warning-text">
                Des modifications ne sont pas enregistrées.
              </p>
            )}
            {!canApprove(offer) && (
              <p className="mt-3 text-[10px] leading-relaxed text-muted-foreground">
                Complétez les champs manquants et corrigez les points à vérifier pour activer la
                validation.
              </p>
            )}
            <Link
              to="/offers/$id"
              params={{ id: record.id }}
              className="mt-4 block text-center text-[10px] text-primary"
            >
              Voir le détail de l’offre →
            </Link>
          </section>
          <div className="rounded-xl border border-sage/30 bg-mint/50 p-5">
            <Info size={17} className="mb-2 text-primary" />
            <p className="text-[11px] font-semibold">Vous gardez la main.</p>
            <p className="mt-2 text-[10px] leading-[1.8] text-muted-foreground">
              La validation marque votre offre comme approuvée. Elle ne la publie pas sur ByMap ou
              sur un autre service.
            </p>
          </div>
        </aside>
      </div>
      <Dialog open={confirm} onOpenChange={setConfirm}>
        <DialogContent>
          <DialogHeader>
            <div className="mb-3 flex size-12 items-center justify-center rounded-full bg-mint text-primary">
              <ShieldCheck size={25} />
            </div>
            <DialogTitle>Prêt à donner votre feu vert ?</DialogTitle>
            <DialogDescription>
              Votre offre sera marquée comme validée. Les modifications en cours seront
              enregistrées. Aucune publication sur ByMap ou sur un autre service ne sera effectuée.
            </DialogDescription>
          </DialogHeader>
          <div className="rounded-lg bg-secondary p-4 text-sm font-medium">{offer.title}</div>
          <DialogFooter>
            <Button variant="outline" disabled={busy} onClick={() => setConfirm(false)}>
              Encore un petit regard
            </Button>
            <Button disabled={busy} onClick={() => void validate()}>
              {busy ? <LoaderCircle className="animate-spin" /> : <Check />}Confirmer la validation
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
