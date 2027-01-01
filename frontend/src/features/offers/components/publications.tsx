import { useState } from "react";
import {
  Heart,
  MessageCircle,
  Send,
  Bookmark,
  MoreHorizontal,
  Globe2,
  Pencil,
  Check,
} from "lucide-react";
import type { Publications } from "../types";
import { BusinessIcon, CopyButton } from "@/components/shared/common";
import { Button } from "@/components/ui/button";
import { useOffers } from "../services/provider";
export function PublicationPanel({
  publications,
  business,
  city,
  category,
  onChange,
}: {
  publications: Publications;
  business: string;
  city: string;
  category: string;
  onChange?: (publications: Publications) => void;
}) {
  const { profile } = useOffers();
  const [language, setLanguage] = useState<keyof Publications>(profile.language);
  const [editing, setEditing] = useState(false);
  const text = publications[language];
  return (
    <section className="panel p-5 md:p-6">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-bold">Vos publications prêtes à partager</h2>
          <p className="mt-1 text-[11px] text-muted-foreground">
            Trois langues pour parler à tous vos clients.
          </p>
        </div>
        <Globe2 className="text-primary" size={20} />
      </div>
      <div className="mb-5 flex border-b" role="tablist" aria-label="Langue de la publication">
        {(
          [
            { key: "fr", label: "Français" },
            { key: "ar", label: "العربية" },
            { key: "derja", label: "Derja" },
          ] as const
        ).map((l) => (
          <button
            role="tab"
            aria-selected={language === l.key}
            key={l.key}
            className={`border-b-2 px-4 py-3 text-xs transition-colors ${language === l.key ? "border-primary font-semibold text-primary" : "border-transparent text-muted-foreground hover:text-primary"}`}
            onClick={() => {
              setLanguage(l.key);
              setEditing(false);
            }}
          >
            {l.label}
          </button>
        ))}
      </div>
      <div
        className="overflow-hidden rounded-xl border bg-card"
        role="tabpanel"
        aria-label={`Publication ${language}`}
      >
        <div className="flex items-center gap-3 border-b px-5 py-4">
          <BusinessIcon category={category} />
          <div className="flex-1">
            <p className="text-xs font-semibold">{business}</p>
            <p className="mt-1 text-[10px] text-muted-foreground">
              {city}, Tunisie · Publication préparée
            </p>
          </div>
          <MoreHorizontal size={18} className="text-muted-foreground" />
        </div>
        <div className="px-5 py-5">
          {editing && onChange ? (
            <textarea
              className={`field min-h-[230px] text-[13px] leading-[1.9] ${language === "ar" ? "arabic text-right" : ""}`}
              aria-label="Modifier la publication"
              dir={language === "ar" ? "rtl" : "ltr"}
              value={text}
              onChange={(e) => onChange({ ...publications, [language]: e.target.value })}
            />
          ) : (
            <p
              className={`min-h-[150px] whitespace-pre-wrap text-[13px] leading-[1.9] ${language === "ar" ? "arabic text-right" : ""}`}
              dir={language === "ar" ? "rtl" : "ltr"}
            >
              {text || "Votre publication est vide. Ajoutez votre texte."}
            </p>
          )}
        </div>
        <div
          className="flex items-center gap-3 border-t px-5 py-3 text-muted-foreground"
          aria-hidden="true"
        >
          <Heart size={16} />
          <MessageCircle size={16} />
          <Send size={16} />
          <Bookmark size={16} className="ml-auto" />
        </div>
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
        <span className="text-[10px] text-muted-foreground">
          {text.length} caractères · Aperçu uniquement
        </span>
        <div className="flex gap-2">
          {onChange && (
            <Button variant="ghost" size="sm" onClick={() => setEditing((v) => !v)}>
              {editing ? (
                <>
                  <Check />
                  Terminer
                </>
              ) : (
                <>
                  <Pencil />
                  Modifier le texte
                </>
              )}
            </Button>
          )}
          <CopyButton text={text} />
        </div>
      </div>
    </section>
  );
}
