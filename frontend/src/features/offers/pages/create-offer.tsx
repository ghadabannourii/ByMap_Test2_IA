import { useState, useEffect } from "react";
import { useNavigate } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  Sparkles,
  Store,
  MessageSquareText,
  ArrowRight,
  Check,
  ShieldCheck,
  Globe2,
  LoaderCircle,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { useOffers } from "../services/provider";
import { categories, cities } from "../types";
import { Button } from "@/components/ui/button";
import { PageHeading } from "@/components/shared/common";
import { FieldLabel, StyledSelect } from "@/components/shared/form-controls";
const schema = z.object({
  business_name: z
    .string()
    .trim()
    .min(2, "Indiquez le nom de votre commerce (2 caractères minimum).")
    .max(80),
  category: z.string().min(1, "Choisissez une catégorie."),
  city: z.string().min(1, "Choisissez votre ville."),
  description: z
    .string()
    .trim()
    .min(10, "Décrivez votre offre en au moins 10 caractères.")
    .max(1500, "Votre description ne peut pas dépasser 1 500 caractères."),
});
type FormInput = z.infer<typeof schema>;
const examples = [
  "2 achetées, 1 offerte",
  "20% de réduction sur toute la collection",
  "Café + croissant à prix spécial",
];
const messages = [
  "Analyse de votre promotion…",
  "Structuration de votre offre…",
  "Création de vos publications…",
  "Préparation de votre résultat…",
];
export function CreateOffer() {
  const { profile, generate } = useOffers();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [phase, setPhase] = useState(0);
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<FormInput>({
    resolver: zodResolver(schema),
    defaultValues: {
      business_name: profile.name,
      category: profile.category,
      city: profile.city,
      description: "",
    },
  });
  const description = watch("description");
  useEffect(() => {
    if (!loading) return;
    const timer = setInterval(() => setPhase((p) => Math.min(p + 1, 3)), 450);
    return () => clearInterval(timer);
  }, [loading]);
  const submit = async (data: FormInput) => {
    setLoading(true);
    setPhase(0);
    try {
      const record = await generate(data);
      toast.success("Votre offre est prête à être relue !");
      await navigate({ to: "/offers/$id/review", params: { id: record.id } });
    } catch {
      toast.error("La génération a échoué. Réessayez, votre description est conservée.");
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="page-enter">
      <PageHeading
        title="Une idée. Une belle offre."
        description="Décrivez votre promotion, votre assistant lui donne vie."
      />
      <div className="mb-8 grid max-w-3xl grid-cols-3 gap-2">
        {["Votre commerce", "Votre promotion", "Votre offre"].map((s, i) => (
          <div
            key={s}
            className={`flex items-center gap-2.5 border-b-2 pb-3 ${i === 0 || (i === 1 && description) ? "border-primary text-primary" : "border-border text-muted-foreground"}`}
          >
            <span className="font-heading text-xs font-bold">0{i + 1}</span>
            <span className="text-xs">{s}</span>
          </div>
        ))}
      </div>
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_270px]">
        <form onSubmit={handleSubmit(submit)} className="space-y-5" noValidate>
          <section className="panel p-6 md:p-7">
            <div className="mb-6 flex items-center gap-3">
              <span className="rounded-lg bg-mint p-2.5 text-primary">
                <Store size={20} />
              </span>
              <div>
                <h2 className="text-lg font-bold">Parlons de votre commerce</h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  Quelques informations pour personnaliser votre promotion.
                </p>
              </div>
            </div>
            <div className="space-y-5">
              <div>
                <FieldLabel htmlFor="business-name" required>
                  Nom du commerce
                </FieldLabel>
                <input
                  id="business-name"
                  className="field"
                  placeholder="Ex. Pizza House"
                  {...register("business_name")}
                  aria-invalid={Boolean(errors.business_name)}
                />
                {errors.business_name && (
                  <p className="mt-2 text-xs text-destructive">{errors.business_name.message}</p>
                )}
              </div>
              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <FieldLabel required>Catégorie</FieldLabel>
                  <StyledSelect
                    label="Catégorie du commerce"
                    value={watch("category")}
                    options={categories}
                    onChange={(v) => setValue("category", v, { shouldValidate: true })}
                  />
                  {errors.category && (
                    <p className="mt-2 text-xs text-destructive">{errors.category.message}</p>
                  )}
                </div>
                <div>
                  <FieldLabel required>Ville</FieldLabel>
                  <StyledSelect
                    label="Ville du commerce"
                    value={watch("city")}
                    options={cities}
                    onChange={(v) => setValue("city", v, { shouldValidate: true })}
                  />
                  {errors.city && (
                    <p className="mt-2 text-xs text-destructive">{errors.city.message}</p>
                  )}
                </div>
              </div>
            </div>
          </section>
          <section className="panel p-6 md:p-7">
            <div className="mb-5 flex items-center gap-3">
              <span className="rounded-lg bg-mint p-2.5 text-primary">
                <MessageSquareText size={20} />
              </span>
              <div>
                <h2 className="text-lg font-bold">Quelle offre souhaitez-vous proposer ?</h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  Décrivez-la naturellement. Nous nous chargeons de la structurer.
                </p>
              </div>
            </div>
            <FieldLabel htmlFor="promotion" required>
              Votre idée de promotion
            </FieldLabel>
            <div className="relative">
              <textarea
                id="promotion"
                {...register("description")}
                className="field min-h-[170px] resize-y pb-8 leading-relaxed"
                placeholder="Exemple : Pizza thon, 2 achetées 1 offerte ce week-end…"
                maxLength={1500}
                aria-invalid={Boolean(errors.description)}
              />
              {description && (
                <button
                  type="button"
                  aria-label="Effacer la description"
                  className="absolute right-3 top-3 rounded bg-card p-1 text-muted-foreground"
                  onClick={() => setValue("description", "")}
                >
                  <X size={14} />
                </button>
              )}
              <span className="absolute bottom-3 right-3 text-[10px] text-muted-foreground">
                {description.length} / 1 500
              </span>
            </div>
            {errors.description && (
              <p className="mt-2 text-xs text-destructive">{errors.description.message}</p>
            )}
            <p className="mb-3 mt-4 text-[10px] text-muted-foreground">
              BESOIN D’UN PEU D’INSPIRATION ?
            </p>
            <div className="flex flex-wrap gap-2">
              {examples.map((e) => (
                <button
                  key={e}
                  type="button"
                  className="rounded-full border border-sage/30 bg-mint/50 px-3 py-2 text-[10px] text-primary transition-colors hover:bg-mint"
                  onClick={() => setValue("description", e, { shouldValidate: true })}
                >
                  {e}
                </button>
              ))}
            </div>
            <p className="mt-5 flex items-start gap-2 text-[11px] leading-relaxed text-muted-foreground">
              <Sparkles size={15} className="mt-0.5 shrink-0 text-primary" />
              Ajoutez les produits, prix et dates si vous les connaissez. Les informations
              manquantes seront signalées, jamais inventées.
            </p>
          </section>
          <Button type="submit" disabled={loading} className="h-12 w-full rounded-lg text-sm">
            {loading ? (
              <>
                <LoaderCircle className="animate-spin" />
                {messages[phase]}
              </>
            ) : (
              <>
                <Sparkles />
                Générer mon offre
                <ArrowRight />
              </>
            )}
          </Button>
          {loading && (
            <div role="status" className="panel p-4">
              <div className="flex justify-between text-xs text-primary">
                <span>{messages[phase]}</span>
                <span>{Math.min((phase + 1) * 25, 95)} %</span>
              </div>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-mint">
                <div
                  className="h-full rounded-full bg-primary transition-all"
                  style={{ width: `${(phase + 1) * 25}%` }}
                />
              </div>
            </div>
          )}
          <p className="text-center text-[10px] text-muted-foreground">
            Simulation IA · Votre offre reste sous votre contrôle.
          </p>
        </form>
        <aside className="rounded-2xl border border-sage/30 bg-mint/50 p-6">
          <div className="mb-4 text-primary">
            <Sparkles size={26} strokeWidth={1.4} />
          </div>
          <h3 className="text-lg font-bold leading-snug text-forest">
            Votre inspiration.
            <br />
            Notre coup de pouce.
          </h3>
          <p className="mt-3 text-xs leading-[1.9] text-muted-foreground">
            Une description suffit pour obtenir une proposition claire, soignée et prête à être
            personnalisée.
          </p>
          <div className="mt-6 space-y-5">
            {[
              {
                icon: Check,
                title: "Une offre bien structurée",
                desc: "Tous les détails au même endroit.",
              },
              {
                icon: Globe2,
                title: "Trois langues, une intention",
                desc: "Français, arabe et derja.",
              },
              {
                icon: ShieldCheck,
                title: "Vous avez le dernier mot",
                desc: "Relisez et validez à votre rythme.",
              },
            ].map((a) => (
              <div key={a.title} className="flex items-start gap-2.5">
                <a.icon size={16} className="mt-0.5 shrink-0 text-primary" />
                <div>
                  <p className="text-[11px] font-semibold">{a.title}</p>
                  <p className="mt-1 text-[10px] leading-relaxed text-muted-foreground">{a.desc}</p>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-6 border-t border-sage/30 pt-4 text-[10px] leading-relaxed text-muted-foreground">
            Démonstration : les publications simulées peuvent nécessiter une traduction humaine
            avant utilisation.
          </div>
        </aside>
      </div>
    </div>
  );
}
