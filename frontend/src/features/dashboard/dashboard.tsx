import { Link } from "@tanstack/react-router";
import {
  ArrowRight,
  Sparkles,
  Layers,
  Check,
  Clock3,
  FilePenLine,
  Plus,
  ChevronRight,
  WandSparkles,
  ShieldCheck,
  Globe2,
  ArrowUpRight,
  CheckCircle2,
} from "lucide-react";
import { useOffers } from "@/features/offers/services/provider";
import { Button } from "@/components/ui/button";
import { EmptyState, OfferTable, SectionTitle } from "@/components/shared/common";
import heroImage from "@/assets/image.png";
export function Dashboard() {
  const { offers } = useOffers();
  const stats = [
    {
      label: "Toutes mes offres",
      value: offers.length,
      note: "Vos idées prennent vie",
      icon: Layers,
      tone: "mint",
    },
    {
      label: "Offres validées",
      value: offers.filter((o) => o.status === "approved").length,
      note: "Prêtes à être partagées",
      icon: Check,
      tone: "mint",
    },
    {
      label: "En attente de validation",
      value: offers.filter((o) => o.status === "pending_review").length,
      note: "Un dernier regard suffit",
      icon: Clock3,
      tone: "amber",
    },
    {
      label: "Brouillons",
      value: offers.filter((o) => o.status === "draft").length,
      note: "À continuer à votre rythme",
      icon: FilePenLine,
      tone: "sand",
    },
  ];
  return (
    <div className="page-enter">
      <div className="mb-7 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="eyebrow mb-2.5 text-primary">VOTRE CRÉATIVITÉ, NOTRE INSPIRATION</div>
          <h1 className="text-[28px] font-semibold tracking-[-1px] text-forest sm:text-[32px]">
            Bonjour, et bienvenue <span className="font-normal text-terracotta">✳</span>
          </h1>
          <p className="mt-2 text-[12px] text-muted-foreground">
            Une belle journée pour faire rayonner votre commerce.
          </p>
        </div>
        <span className="hidden items-center gap-2 rounded-lg border bg-card px-3 py-2 text-[10px] text-muted-foreground xl:flex">
          <span className="size-1.5 rounded-full bg-primary" />
          Vendredi 1 janvier 2027
        </span>
      </div>
      <section className="relative mb-7 grid min-h-[290px] overflow-hidden rounded-2xl border border-sage/25 bg-[linear-gradient(135deg,rgba(234,243,236,1)_0%,rgba(248,246,240,1)_55%,rgba(237,231,218,0.75)_100%)] sm:grid-cols-[1.35fr_1fr]">
        <div className="pointer-events-none absolute -left-10 -top-10 size-44 rounded-full bg-sage/20 blur-2xl" />
        <div className="pointer-events-none absolute bottom-0 left-1/3 size-32 rounded-full bg-terracotta/10 blur-2xl" />
        <div className="relative z-10 px-4 py-8 md:px-6 md:py-9">
          <span className="mb-4 inline-flex items-center gap-1.5 rounded-full border border-primary/15 bg-card/55 px-2.5 py-1 text-[9px] font-medium tracking-[0.3px] text-primary shadow-sm">
            <Sparkles size={11} />
            VOTRE NOUVEL ALLIÉ CRÉATIF
          </span>
          <h2 className="max-w-lg text-[30px] font-semibold leading-[1.2] tracking-[-1.3px] text-forest md:text-[36px]">
            Vos bonnes idées méritent
            <br className="hidden xl:block" /> de{" "}
            <span className="relative">
              belles offres.
              <svg
                className="absolute -bottom-2 left-0 w-full text-sage"
                viewBox="0 0 200 12"
                aria-hidden="true"
              >
                <path d="M2 8Q100 -2 198 5" fill="none" stroke="currentColor" strokeWidth="3" />
              </svg>
            </span>
          </h2>
          <p className="mt-5 max-w-[340px] text-[13px] leading-[1.9] text-forest/70">
            Donnez vie à vos idées promotionnelles.
            <br />
            Votre assistant IA s’occupe du reste.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Button asChild className="h-11 rounded-lg px-5 text-[12px] shadow-sm">
              <Link to="/create">
                <Plus size={15} />
                Créer une nouvelle offre
                <ArrowRight size={15} />
              </Link>
            </Button>
            <span className="text-[10px] text-muted-foreground">En moins d’une minute</span>
          </div>
          <div className="mt-4 flex items-center gap-1.5 text-[10px] text-forest/60">
            <CheckCircle2 size={11} className="text-primary" />
            Simple, multilingue, et toujours sous votre contrôle.
          </div>
        </div>
        <div className="relative hidden min-h-[260px] sm:block">
          <img
            src={heroImage}
            alt="Illustration d'une boutique locale et de promotions"
            className="absolute inset-0 size-full object-cover object-[80%_center] [mask-image:linear-gradient(to_right,transparent_0%,black_12%,black_100%)]"
            fetchPriority="high"
          />
          <div className="absolute bottom-6 right-5 flex items-center gap-2 rounded-xl border border-card/80 bg-card/92 px-3.5 py-2.5 shadow-sm backdrop-blur-sm">
            <span className="rounded-full bg-mint p-1.5 text-primary ring-1 ring-sage/30">
              <Sparkles size={13} />
            </span>
            <div>
              <p className="text-[10px] font-semibold text-forest">De l’idée à l’offre</p>
              <p className="mt-0.5 text-[9px] text-muted-foreground">en quelques instants</p>
            </div>
          </div>
        </div>
      </section>
      <section className="mb-8 grid grid-cols-2 gap-3 xl:grid-cols-4">
        {stats.map((s, i) => (
          <div
            key={s.label}
            className="panel group relative overflow-hidden p-4 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[0_8px_24px_rgba(22,61,54,0.06)] md:p-5"
          >
            <div className={`absolute inset-x-0 top-0 h-0.5 ${s.tone === "amber" ? "bg-amber/70" : s.tone === "sand" ? "bg-sage/50" : "bg-primary/60"}`} />
            <div className="mb-4 flex items-center justify-between">
              <span className="text-[10px] font-medium text-muted-foreground">{s.label}</span>
              <span
                className={`rounded-lg p-2 transition-colors ${s.tone === "amber" ? "bg-warning-bg text-warning-text" : s.tone === "sand" ? "bg-sand/55 text-muted-foreground" : "bg-mint text-primary group-hover:bg-primary group-hover:text-primary-foreground"}`}
              >
                <s.icon size={16} strokeWidth={1.7} />
              </span>
            </div>
            <div className="flex items-end gap-2">
              <p className="font-heading text-[30px] font-semibold leading-none tracking-[-1px] text-forest">
                {String(s.value).padStart(2, "0")}
              </p>
              {i === 1 && <span className="mb-1 text-[9px] font-medium text-primary">↗ Prêtes à partager</span>}
            </div>
            <p className="mt-3 text-[10px] leading-relaxed text-muted-foreground">{s.note}</p>
          </div>
        ))}
      </section>
      <SectionTitle subtitle="Le prochain petit pas pour votre commerce.">
        À vous de jouer
      </SectionTitle>
      <section className="mb-8 grid gap-3 md:grid-cols-3">
        {[
          {
            title: "Une idée de promotion ?",
            desc: "Transformez-la en une offre qui donne envie.",
            label: "Créer une offre",
            icon: WandSparkles,
            to: "/create" as const,
            search: {},
          },
          {
            title: "La touche finale",
            desc: `${stats[2]?.value ?? 0} offres attendent votre feu vert.`,
            label: "Relire mes offres",
            icon: ShieldCheck,
            to: "/offers" as const,
            search: { status: "pending_review" },
          },
          {
            title: "Un peu d’inspiration",
            desc: "Retrouvez vos précédentes bonnes idées.",
            label: "Explorer mes offres",
            icon: FilesIcon,
            to: "/offers" as const,
            search: {},
          },
        ].map((a, i) => (
          <Link
            key={a.title}
            to={a.to}
            search={a.search}
            className="group panel flex gap-3.5 p-5 transition-all hover:border-sage hover:shadow-sm"
          >
            <span
              className={`flex size-10 shrink-0 items-center justify-center rounded-xl ${i === 0 ? "bg-mint text-primary" : i === 1 ? "bg-warning-bg text-warning-text" : "bg-sand/50 text-terracotta"}`}
            >
              <a.icon size={20} strokeWidth={1.5} />
            </span>
            <div className="min-w-0">
              <h3 className="text-xs font-bold">{a.title}</h3>
              <p className="mt-2 text-[10px] leading-relaxed text-muted-foreground">{a.desc}</p>
              <span className="mt-3.5 flex items-center gap-1 text-[10px] font-medium text-primary">
                {a.label}
                <ArrowUpRight
                  size={12}
                  className="transition-transform group-hover:translate-x-0.5"
                />
              </span>
            </div>
          </Link>
        ))}
      </section>
      <SectionTitle
        subtitle="Vos dernières idées, au même endroit."
        action={
          <Link
            to="/offers"
            className="group flex items-center gap-1 text-[10px] font-medium text-primary"
          >
            Toutes les offres
            <ChevronRight size={13} className="transition-transform group-hover:translate-x-0.5" />
          </Link>
        }
      >
        Vos offres récentes
      </SectionTitle>
      <section className="panel overflow-hidden">
        {offers.length > 0 ? (
          <>
            <OfferTable offers={offers.slice(0, 5)} />
            <div className="flex items-center justify-between border-t bg-secondary/20 px-5 py-3.5 text-[10px] text-muted-foreground">
              <span>
                {Math.min(5, offers.length)} offre{Math.min(5, offers.length) > 1 ? "s" : ""} affichée{Math.min(5, offers.length) > 1 ? "s" : ""} sur {offers.length}
              </span>
              <span className="flex items-center gap-1.5">
                <span className="size-1.5 rounded-full bg-primary" />
                Tout est à jour
              </span>
            </div>
          </>
        ) : (
          <EmptyState
            title="Aucune offre pour le moment"
            description="Commencez par une idée simple. Votre assistant la transformera en offre prête à relire."
            action={
              <Button asChild>
                <Link to="/create">
                  <Plus size={14} />
                  Créer ma première offre
                </Link>
              </Button>
            }
          />
        )}
      </section>
      <div className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-sage/25 bg-mint/45 px-5 py-4">
        <div className="flex items-center gap-3">
          <Globe2 className="text-primary" size={21} strokeWidth={1.5} />
          <div>
            <p className="text-[11px] font-medium text-forest">
              Votre commerce, dans toutes les langues.
            </p>
            <p className="mt-1 text-[10px] text-muted-foreground">
              Des publications en français, arabe et derja pour parler à tous vos clients.
            </p>
          </div>
        </div>
        <span className="rounded-full border border-sage/35 bg-card/50 px-3 py-1.5 text-[9px] text-primary">
          FR <span className="mx-2 opacity-40">·</span> عربي{" "}
          <span className="mx-2 opacity-40">·</span> DERJA
        </span>
      </div>
    </div>
  );
}
function FilesIcon(props: { size?: number; strokeWidth?: number }) {
  return <FilePenLine {...props} />;
}
