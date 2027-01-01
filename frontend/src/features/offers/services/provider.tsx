import { createContext, useContext, useState, type ReactNode } from "react";
import { initialOffers } from "./data";
import { createMockRepository } from "./mock";
import type { OfferGenerationInput, OfferRecord } from "../types";
type Store = {
  offers: OfferRecord[];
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
export function OffersProvider({ children }: { children: ReactNode }) {
  const [repository] = useState(createMockRepository);
  const [offers, setOffers] = useState(initialOffers);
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
