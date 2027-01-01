import { useEffect, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "@tanstack/react-router";
import {
  LayoutDashboard,
  Sparkles,
  Files,
  Settings,
  ChevronDown,
  Bell,
  Search,
  Plus,
  ArrowUpRight,
  HelpCircle,
  Menu,
  X,
  CheckCheck,
  ChevronRight,
} from "lucide-react";
import { BrandMark } from "@/components/shared/common";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { useOffers } from "@/features/offers/services/provider";
const navigation = [
  { path: "/" as const, title: "Vue d’ensemble", icon: LayoutDashboard },
  { path: "/create" as const, title: "Créer une offre", icon: Sparkles },
  { path: "/offers" as const, title: "Mes offres", icon: Files },
  { path: "/settings" as const, title: "Paramètres", icon: Settings },
];
export function AppShell({ children }: { children: ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { profile, offers } = useOffers();
  const [drawer, setDrawer] = useState(false);
  const [help, setHelp] = useState(false);
  const [query, setQuery] = useState("");
  const [read, setRead] = useState(false);
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  useEffect(() => setDrawer(false), [location.pathname]);
  const current =
    navigation.find((n) =>
      n.path === "/" ? location.pathname === "/" : location.pathname.startsWith(n.path),
    )?.title ?? "Détail de l’offre";
  const pending = offers.filter((o) => o.status === "pending_review").length;
  return (
    <div
      className={`min-h-screen ${profile.compact ? "compact-mode" : ""}`}
      data-testid={ready ? "app-ready" : "app-loading"}
    >
      {drawer && (
        <button
          className="fixed inset-0 z-40 bg-forest/40 backdrop-blur-sm lg:hidden"
          onClick={() => setDrawer(false)}
          aria-label="Fermer le menu"
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-[232px] flex-col bg-forest px-5 text-primary-foreground transition-transform lg:translate-x-0 ${drawer ? "translate-x-0" : "-translate-x-full"}`}
      >
        <Link to="/" className="mb-10 mt-9 flex items-center gap-2.5 px-2">
          <BrandMark className="size-8 text-sage" />
          <div>
            <div className="font-heading text-[21px] font-bold tracking-[-.6px]">
              copilot
              <span className="ml-1.5 rounded border border-sage/30 px-1 py-0.5 align-middle text-[9px] font-medium tracking-[.8px] text-sage">
                PRO
              </span>
            </div>
            <p className="mt-1 text-[9px] tracking-[1px] text-sage/85">VOTRE ASSISTANT CRÉATIF</p>
          </div>
        </Link>
        <div className="eyebrow mb-4 px-3 text-sage/60">ESPACE DE TRAVAIL</div>
        <nav className="space-y-1.5">
          {navigation.map((n) => {
            const active =
              n.path === "/" ? location.pathname === "/" : location.pathname.startsWith(n.path);
            return (
              <Link
                key={n.path}
                to={n.path}
                className={`flex items-center gap-3 rounded-lg px-3 py-3 text-xs transition-all ${active ? "bg-sage/15 font-semibold text-primary-foreground" : "text-primary-foreground/65 hover:bg-sage/10 hover:text-primary-foreground"}`}
              >
                <n.icon size={17} strokeWidth={1.7} />
                {n.title}
                {n.path === "/offers" && (
                  <span className="ml-auto rounded bg-primary-foreground/10 px-1.5 py-0.5 text-[9px]">
                    {offers.length}
                  </span>
                )}
                {active && n.path !== "/offers" && (
                  <span className="ml-auto size-1.5 rounded-full bg-sage" />
                )}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto">
          <div className="mb-5 rounded-xl border border-sage/15 bg-sage/[.06] px-4 py-5">
            <span className="flex items-center gap-2 text-sage">
              <Sparkles size={17} />
              <span className="text-xs font-semibold">Une idée, une belle offre.</span>
            </span>
            <p className="mb-4 mt-2.5 text-[11px] leading-[1.8] text-primary-foreground/55">
              Laissez votre créativité parler.
              <br />
              On s’occupe du reste.
            </p>
            <Link
              to="/create"
              className="flex items-center justify-between text-[11px] font-medium text-sage"
            >
              C’est parti <ArrowUpRight size={14} />
            </Link>
          </div>
          <button
            onClick={() => setHelp(true)}
            className="mb-5 flex w-full items-center gap-2.5 px-3 text-xs text-primary-foreground/65"
          >
            <HelpCircle size={17} />
            Un coup de main ?<ArrowUpRight className="ml-auto" size={13} />
          </button>
          <div className="flex items-center gap-3 border-t border-sage/15 py-5">
            <div className="flex size-9 items-center justify-center rounded-full bg-sage/20 text-xs font-semibold text-sage">
              {profile.owner.slice(0, 1).toUpperCase()}
              {profile.name.slice(0, 1).toUpperCase()}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium">{profile.owner}</p>
              <p className="mt-1 truncate text-[10px] text-primary-foreground/45">
                {profile.name} · {profile.city}
              </p>
            </div>
            <Link to="/settings" aria-label="Paramètres du profil">
              <Settings size={15} className="text-sage/60" />
            </Link>
          </div>
        </div>
      </aside>
      <div className="lg:ml-[232px]">
        <header className="flex h-[82px] items-center justify-between gap-4 border-b bg-card/80 px-5 md:px-9">
          <div className="flex min-w-0 items-center gap-3">
            <button
              className="lg:hidden"
              onClick={() => setDrawer(true)}
              aria-label="Ouvrir le menu"
            >
              <Menu size={22} />
            </button>
            <span className="hidden text-xs text-muted-foreground sm:inline">
              Espace de travail
            </span>
            <ChevronRight className="hidden text-muted-foreground sm:block" size={13} />
            <span className="truncate text-xs font-medium">{current}</span>
          </div>
          <div className="flex shrink-0 items-center gap-3 md:gap-5">
            <form
              className="hidden items-center gap-2 text-muted-foreground xl:flex"
              onSubmit={(e) => {
                e.preventDefault();
                void navigate({ to: "/offers", search: { q: query } });
              }}
            >
              <Search size={15} />
              <input
                aria-label="Recherche rapide"
                className="w-[135px] bg-transparent text-[11px] outline-none"
                placeholder="Rechercher une offre…"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <kbd className="rounded border px-1.5 py-0.5 text-[9px]">↵</kbd>
            </form>
            <span className="hidden h-5 w-px bg-border md:block" />
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button aria-label="Notifications" className="relative p-1.5">
                  <Bell size={18} strokeWidth={1.5} />
                  {!read && pending > 0 && profile.notifications && (
                    <span className="absolute right-1.5 top-1 size-1.5 rounded-full bg-terracotta ring-2 ring-card" />
                  )}
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-72 p-3">
                <p className="mb-2 text-sm font-semibold">Notifications</p>
                <DropdownMenuItem asChild>
                  <Link to="/offers" search={{ status: "pending_review" }}>
                    <Sparkles className="text-primary" />
                    <span>{pending} offres attendent votre validation.</span>
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => setRead(true)}>
                  <CheckCheck />
                  {read ? "Toutes les notifications sont lues" : "Tout marquer comme lu"}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button className="flex items-center gap-2" aria-label="Mon profil">
                  <span className="flex size-8 items-center justify-center rounded-full border border-sand bg-sand text-[11px] font-semibold text-forest">
                    {profile.owner.slice(0, 1).toUpperCase()}
                    {profile.name.slice(0, 1).toUpperCase()}
                  </span>
                  <ChevronDown size={12} className="hidden text-muted-foreground sm:block" />
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem asChild>
                  <Link to="/settings">Mon profil & préférences</Link>
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => setHelp(true)}>
                  À propos de la démonstration
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            <Button asChild className="hidden h-9 rounded-lg px-3 text-[11px] sm:inline-flex">
              <Link to="/create">
                <Plus size={14} />
                Créer une offre
              </Link>
            </Button>
          </div>
        </header>
        <main className="mx-auto max-w-[1450px] px-5 pb-12 pt-8 md:px-9 md:pt-9">{children}</main>
        <footer className="mx-5 flex flex-wrap justify-between gap-2 border-t py-5 text-[10px] text-muted-foreground md:mx-9">
          <span>Un peu d’inspiration. Beaucoup de possibilités.</span>
          <span>
            Fait avec soin, pour les commerces d’ici.{" "}
            <span className="ml-1 text-terracotta">✳</span>
          </span>
        </footer>
      </div>
      <Dialog open={help} onOpenChange={setHelp}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Bienvenue dans Copilot Pro</DialogTitle>
            <DialogDescription>
              Votre espace de démonstration pour créer des offres en toute confiance.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 text-sm leading-relaxed">
            <p>
              <b>1.</b> Décrivez votre promotion et renseignez votre commerce.
            </p>
            <p>
              <b>2.</b> Relisez les informations et complétez les champs manquants.
            </p>
            <p>
              <b>3.</b> Validez votre offre, puis copiez vos publications.
            </p>
            <div className="rounded-lg bg-mint p-4 text-primary">
              Cette démonstration utilise des données fictives. Aucune IA réelle, aucun compte et
              aucune publication externe. Les modifications restent disponibles pendant cette
              session et sont réinitialisées au rechargement.
            </div>
          </div>
          <Button onClick={() => setHelp(false)}>J’ai compris</Button>
        </DialogContent>
      </Dialog>
    </div>
  );
}
