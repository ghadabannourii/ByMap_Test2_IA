/**
 * Repository HTTP — remplace createMockRepository() pour les appels réels.
 *
 * Expose exactement la même interface que le mock :
 *   generateOfferMock  → POST   /api/v1/offers
 *   getOffersMock      → GET    /api/v1/offers
 *   getOfferByIdMock   → GET    /api/v1/offers/{id}
 *   updateOfferMock    → PATCH  /api/v1/offers/{id}
 *   approveOfferMock   → POST   /api/v1/offers/{id}/approve
 *
 * provider.tsx choisit ce repository ou le mock selon VITE_USE_MOCK_API.
 * Le reste de l'application (pages, composants) ne change pas.
 *
 * Conversion de format :
 * Le backend retourne { business: { business_name, category, city } }
 * Le frontend attend   { business: { business_name, category, city } }  ← même shape
 * Les types OfferRecord du frontend correspondent exactement aux
 * OfferRecordResponse du backend — aucune transformation nécessaire.
 */

import { apiClient } from "@/lib/api-client";
import type { OfferGenerationInput, OfferRecord } from "../types";

const PREFIX = "/api/v1/offers";

/** Shape de la réponse liste du backend */
interface OffersListResponse {
  items: OfferRecord[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

/** Crée un repository qui appelle le vrai backend FastAPI. */
export function createApiRepository() {
  return {
    // ── Génération ────────────────────────────────────────────────────────────
    async generateOfferMock(input: OfferGenerationInput): Promise<OfferRecord> {
      return apiClient.post<OfferRecord>(PREFIX, {
        business_name: input.business_name,
        category: input.category,
        city: input.city,
        description: input.description,
      });
    },

    // ── Lecture liste ─────────────────────────────────────────────────────────
    async getOffersMock(): Promise<OfferRecord[]> {
      const response = await apiClient.get<OffersListResponse>(PREFIX, {
        limit: 100,
        offset: 0,
      });
      return response.items;
    },

    // ── Lecture par ID ────────────────────────────────────────────────────────
    async getOfferByIdMock(id: string): Promise<OfferRecord | null> {
      try {
        return await apiClient.get<OfferRecord>(`${PREFIX}/${id}`);
      } catch (err: unknown) {
        // 404 → null (même comportement que le mock)
        if (err instanceof Error && err.name === "ApiError") {
          const apiErr = err as import("@/lib/api-client").ApiError;
          if (apiErr.status === 404) return null;
        }
        throw err;
      }
    },

    // ── Modification ──────────────────────────────────────────────────────────
    async updateOfferMock(
      id: string,
      data: Pick<OfferRecord, "offer" | "publications">,
    ): Promise<OfferRecord> {
      return apiClient.patch<OfferRecord>(`${PREFIX}/${id}`, {
        title: data.offer.title,
        products: data.offer.products,
        price: data.offer.price,
        discount: data.offer.discount,
        start_date: data.offer.start_date,
        end_date: data.offer.end_date,
        conditions: data.offer.conditions,
        publication_fr: data.publications.fr,
        publication_ar: data.publications.ar,
        publication_derja: data.publications.derja,
      });
    },

    // ── Approbation ───────────────────────────────────────────────────────────
    async approveOfferMock(id: string): Promise<OfferRecord> {
      return apiClient.post<OfferRecord>(`${PREFIX}/${id}/approve`);
    },
  };
}
