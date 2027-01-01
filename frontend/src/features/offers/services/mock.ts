import { initialOffers } from "./data";
import { analyzeOffer, buildGeneration, canApprove } from "./generation";
import type { OfferGenerationInput, OfferRecord } from "../types";
export const mockDelay = (ms = 350) => new Promise<void>((resolve) => setTimeout(resolve, ms));
// A browser-session mock repository, never a remote service or persistent data store.
export function createMockRepository() {
  let records = initialOffers();
  return {
    async getOffersMock() {
      await mockDelay();
      return structuredClone(records);
    },
    async getOfferByIdMock(id: string) {
      await mockDelay();
      return structuredClone(records.find((r) => r.id === id) ?? null);
    },
    async generateOfferMock(input: OfferGenerationInput) {
      await mockDelay(1800);
      const now = new Date().toISOString();
      const record: OfferRecord = {
        ...buildGeneration(input),
        id: `offre-${Date.now()}`,
        business: input,
        created_at: now,
        updated_at: now,
        history: [{ label: "Offre générée", date: now }],
      };
      records = [record, ...records];
      return structuredClone(record);
    },
    async updateOfferMock(id: string, data: Pick<OfferRecord, "offer" | "publications">) {
      await mockDelay();
      const previous = records.find((r) => r.id === id);
      if (!previous) throw new Error("Cette offre est introuvable.");
      const now = new Date().toISOString();
      const next: OfferRecord = {
        ...previous,
        ...structuredClone(data),
        ...analyzeOffer(data.offer),
        status: previous.status === "approved" ? "pending_review" : previous.status,
        updated_at: now,
        history: [...previous.history, { label: "Offre modifiée", date: now }],
      };
      records = records.map((r) => (r.id === id ? next : r));
      return structuredClone(next);
    },
    async approveOfferMock(id: string) {
      await mockDelay();
      const previous = records.find((r) => r.id === id);
      if (!previous) throw new Error("Cette offre est introuvable.");
      if (!canApprove(previous.offer))
        throw new Error("Complétez les informations et corrigez les alertes avant de valider.");
      if (previous.status === "approved") return structuredClone(previous);
      const now = new Date().toISOString();
      const next: OfferRecord = {
        ...previous,
        status: "approved",
        updated_at: now,
        history: [...previous.history, { label: "Offre validée", date: now }],
      };
      records = records.map((r) => (r.id === id ? next : r));
      return structuredClone(next);
    },
  };
}
