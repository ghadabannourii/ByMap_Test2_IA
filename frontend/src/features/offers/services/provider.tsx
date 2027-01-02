import { createContext, useContext, useState, useEffect, type ReactNode } from "react";
import { initialOffers } from "./data";
import { createMockRepository } from "./mock";
import { createApiRepository } from "./api";
import type { OfferGenerationInput, OfferRecord } from "../types";
type Store = {
  offers: OfferRecord[];
  loading: boolean;
  generate: (input: OfferGenerationInput) => Promise<OfferRecord>;
  update: (id: string, data: Pick<OfferRecord, "offer" | "publications">) => Promise<OfferRecord>;
  approve: (id: string) => Promise<OfferRecord>;
  profile: BusinessProfile;
  setProfile: (profile: BusinessProfile) => void;
};
export interface BusinessProfile {
  name: string;
  category: string;
  city: string;
  email: string;
  owner: string;
  language: "fr" | "ar" | "derja";
  compact: boolean;
  notifications: boolean;
}
const Context = createContext<Store | null>(null);

/**
 * Sélectionne le repository selon VITE_USE_MOCK_API.
 * - "true"  → mock in-memory (aucun appel réseau, données de démo)
 * - "false" → repository HTTP (appels au backend FastAPI)
 * Par défaut : mock (sécurité si la variable n'est pas définie).
 */
const USE_MOCK = import.meta.env.VITE_USE_MOCK_API !== "false";

function createRepository() {
  return USE_MOCK ? createMockRepository() : createApiRepository();
}

export function OffersProvider({ children }: { children: ReactNode }) {
  const [repository] = useState(createRepository);
  // En mode mock : initialiser avec les données de démo
  // En mode API  : démarrer vide, puis charger depuis le backend
  const [offers, setOffers] = useState<OfferRecord[]>(USE_MOCK ? initialOffers() : []);
  const [loading, setLoading] = useState(!USE_MOCK);
  const [profile, setProfile] = useState<BusinessProfile>({
    name: "Pizza House",
    category: "Pizzeria",
    city: "Tunis",
    email: "bonjour@example.com",
    owner: "Amine",
    language: "fr",
    compact: false,
    notifications: true,
  });

  // Chargement initial des offres depuis le backend (mode API uniquement)
  useEffect(() => {
    if (USE_MOCK) return;
    let cancelled = false;

    const load = async (attempt = 1) => {
      try {
        const records = await repository.getOffersMock();
        if (!cancelled) {
          setOffers(records);
          setLoading(false);
        }
      } catch {
        // Retry une fois après 5s (cold start Render ~30s)
        if (!cancelled && attempt < 3) {
          setTimeout(() => load(attempt + 1), 5000);
        } else if (!cancelled) {
          setLoading(false);
        }
      }
    };

    load();
    return () => { cancelled = true; };
  }, [repository]);
  const replace = (next: OfferRecord) => {
    setOffers((previous) =>
      previous.some((r) => r.id === next.id)
        ? previous.map((r) => (r.id === next.id ? next : r))
        : [next, ...previous],
    );
    return next;
  };
  return (
    <Context.Provider
      value={{
        offers,
        loading,
        profile,
        setProfile,
        generate: async (input) => replace(await repository.generateOfferMock(input)),
        update: async (id, data) => replace(await repository.updateOfferMock(id, data)),
        approve: async (id) => replace(await repository.approveOfferMock(id)),
      }}
    >
      {children}
    </Context.Provider>
  );
}
export function useOffers() {
  const store = useContext(Context);
  if (!store) throw new Error("OffersProvider is required");
  return store;
}
