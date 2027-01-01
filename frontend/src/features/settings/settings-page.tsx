import { useState } from "react";
import { Store, Globe2, SlidersHorizontal, UserRound, Save, Info } from "lucide-react";
import { toast } from "sonner";
import { z } from "zod";
import { useOffers } from "@/features/offers/services/provider";
import { categories, cities } from "@/features/offers/types";
import { PageHeading } from "@/components/shared/common";
import { FieldLabel, StyledSelect } from "@/components/shared/form-controls";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
const settingsSchema = z.object({
  name: z.string().trim().min(2),
  owner: z.string().trim().min(2),
  email: z.email(),
});
export function SettingsPage() {
  const { profile, setProfile } = useOffers();
  const [form, setForm] = useState(profile);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settingsSchema.safeParse(form).success) {
      setError(
        "Indiquez un nom de commerce, un prénom (2 caractères minimum) et une adresse e-mail valide.",
      );
      return;
    }
    setError("");
    setSaving(true);
    await new Promise<void>((r) => setTimeout(r, 350));
    setProfile({ ...form, name: form.name.trim(), owner: form.owner.trim() });
    setSaving(false);
    toast.success("Vos préférences ont été enregistrées pour cette session.");
  };
  return (
    <div className="page-enter">
      <PageHeading
        title="Un espace qui vous ressemble"
        description="Votre commerce, vos langues, vos préférences. Tout simplement."
      />
      <form onSubmit={(e) => void save(e)} className="max-w-3xl space-y-5">
        <section className="panel p-6">
          <h2 className="mb-5 flex items-center gap-2 text-base font-bold">
            <Store size={19} className="text-primary" />
            Profil du commerce
          </h2>
          <div className="mb-5">
            <FieldLabel htmlFor="settings-name">Nom du commerce</FieldLabel>
            <input
              id="settings-name"
              className="field"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <FieldLabel>Catégorie</FieldLabel>
              <StyledSelect
                label="Catégorie"
                value={form.category}
                options={categories}
                onChange={(category) => setForm({ ...form, category })}
              />
            </div>
            <div>
              <FieldLabel>Ville</FieldLabel>
              <StyledSelect
                label="Ville"
                value={form.city}
                options={cities}
                onChange={(city) => setForm({ ...form, city })}
              />
            </div>
          </div>
        </section>
        <section className="panel p-6">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold">
            <Globe2 size={19} className="text-primary" />
            Préférences linguistiques
          </h2>
          <p className="mb-4 text-xs text-muted-foreground">
            Choisissez la langue affichée en premier dans vos publications.
          </p>
          <div className="grid grid-cols-3 gap-3">
            {(
              [
                { key: "fr", label: "Français", sub: "Bonjour !" },
                { key: "ar", label: "العربية", sub: "مرحبا !" },
                { key: "derja", label: "Derja", sub: "3aslema !" },
              ] as const
            ).map((l) => (
              <button
                key={l.key}
                type="button"
                aria-pressed={form.language === l.key}
                className={`rounded-xl border p-4 text-left transition-colors ${form.language === l.key ? "border-primary bg-mint" : "hover:bg-secondary"}`}
                onClick={() => setForm({ ...form, language: l.key })}
              >
                <span className="text-xs font-semibold">{l.label}</span>
                <span className="mt-2 block text-[10px] text-muted-foreground">{l.sub}</span>
              </button>
            ))}
          </div>
        </section>
        <section className="panel p-6">
          <h2 className="mb-5 flex items-center gap-2 text-base font-bold">
            <SlidersHorizontal size={19} className="text-primary" />
            Votre interface
          </h2>
          <div className="flex items-center justify-between gap-4">
            <div>
              <label htmlFor="compact" className="text-xs font-medium">
                Affichage compact
              </label>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Des lignes plus resserrées dans vos listes d’offres.
              </p>
            </div>
            <Switch
              id="compact"
              checked={form.compact}
              onCheckedChange={(compact) => setForm({ ...form, compact })}
            />
          </div>
          <div className="mt-5 flex items-center justify-between gap-4 border-t pt-5">
            <div>
              <label htmlFor="notifications" className="text-xs font-medium">
                Indicateur de notifications
              </label>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Signaler les offres qui attendent votre validation.
              </p>
            </div>
            <Switch
              id="notifications"
              checked={form.notifications}
              onCheckedChange={(notifications) => setForm({ ...form, notifications })}
            />
          </div>
        </section>
        <section className="panel p-6">
          <h2 className="mb-5 flex items-center gap-2 text-base font-bold">
            <UserRound size={19} className="text-primary" />
            Informations du compte
          </h2>
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <FieldLabel htmlFor="owner">Prénom</FieldLabel>
              <input
                id="owner"
                className="field"
                value={form.owner}
                onChange={(e) => setForm({ ...form, owner: e.target.value })}
              />
            </div>
            <div>
              <FieldLabel htmlFor="email">Adresse e-mail de démonstration</FieldLabel>
              <input
                id="email"
                type="email"
                className="field"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
          </div>
        </section>
        {error && (
          <p role="alert" className="text-xs text-destructive">
            {error}
          </p>
        )}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <Button
            variant="outline"
            type="button"
            onClick={() => {
              setForm(profile);
              setError("");
              toast.info("Modifications annulées.");
            }}
          >
            Annuler les modifications
          </Button>
          <Button type="submit" disabled={saving}>
            <Save />
            {saving ? "Enregistrement…" : "Enregistrer mes préférences"}
          </Button>
        </div>
        <p className="flex gap-2 rounded-lg bg-mint p-4 text-[11px] leading-relaxed text-muted-foreground">
          <Info size={16} className="shrink-0 text-primary" />
          Ces valeurs fictives restent dans cette session uniquement. Ne renseignez pas de données
          personnelles réelles.
        </p>
      </form>
    </div>
  );
}
