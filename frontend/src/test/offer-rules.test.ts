import { describe, expect, it } from "vitest";
import { buildGeneration, analyzeOffer, canApprove } from "@/features/offers/services/generation";
import { createMockRepository } from "@/features/offers/services/mock";
const input = {
  business_name: "Pizza House",
  category: "Pizzeria",
  city: "Tunis",
  description: "Pizza thon, 2 achetées 1 offerte ce week-end",
};
describe("Merchant offer rules", () => {
  it("never invents an exact price when none is given", () => {
    expect(buildGeneration(input).offer.price).toBeNull();
  });
  it("never invents dates from a relative period", () => {
    const offer = buildGeneration(input).offer;
    expect(offer.start_date).toBeNull();
    expect(offer.end_date).toBeNull();
  });
  it("does not treat prices, periods or discount clauses as products", () => {
    expect(
      buildGeneration({
        ...input,
        description: "Pizza thon, 2 achetées 1 offerte, à 24 TND, du 2027-01-02 au 2027-01-10",
      }).offer.products,
    ).toEqual(["Pizza thon"]);
  });
  it("uses an explicitly supplied TND price", () => {
    expect(buildGeneration({ ...input, description: "Pizza thon à 12,500 TND" }).offer.price).toBe(
      12.5,
    );
  });
  it("uses explicitly supplied ISO dates", () => {
    const offer = buildGeneration({
      ...input,
      description: "Pizza thon du 2027-01-02 au 2027-01-10",
    }).offer;
    expect(offer.start_date).toBe("2027-01-02");
    expect(offer.end_date).toBe("2027-01-10");
  });
  it("rejects invalid dates rather than inventing a replacement", () => {
    expect(
      buildGeneration({ ...input, description: "Pizza thon le 2027-02-30" }).offer.start_date,
    ).toBeNull();
  });
  it("marks missing fields for human completion", () => {
    expect(buildGeneration(input).missing_fields).toEqual(
      expect.arrayContaining(["Prix", "Date de début", "Date de fin", "Conditions"]),
    );
  });
  it("requires complete information before approval", () => {
    expect(canApprove(buildGeneration(input).offer)).toBe(false);
  });
  it("flags a potentially misleading absolute claim", () => {
    const offer = buildGeneration({ ...input, description: "Le meilleur prix garanti" }).offer;
    expect(analyzeOffer(offer).warnings.length).toBeGreaterThan(0);
  });
  it("prevents approval when the end is before the start", () => {
    const offer = {
      ...buildGeneration(input).offer,
      price: 12,
      start_date: "2027-01-10",
      end_date: "2027-01-02",
      conditions: ["En magasin"],
    };
    expect(canApprove(offer)).toBe(false);
  });
  it("prevents approval for negative prices", () => {
    const offer = {
      ...buildGeneration(input).offer,
      price: -1,
      start_date: "2027-01-02",
      end_date: "2027-01-10",
      conditions: ["En magasin"],
    };
    expect(canApprove(offer)).toBe(false);
  });
  it("approval changes only the mock status, not external publication", async () => {
    const repo = createMockRepository();
    const next = await repo.approveOfferMock("offre-1");
    expect(next.status).toBe("approved");
    expect(next.history.at(-1)?.label).toBe("Offre validée");
    expect(next).not.toHaveProperty("published");
  });
  it("editing a validated offer requires a fresh human approval", async () => {
    const repo = createMockRepository();
    const r = await repo.getOfferByIdMock("offre-2");
    if (!r) throw new Error("Missing test fixture");
    const next = await repo.updateOfferMock(r.id, {
      offer: { ...r.offer, title: "Nouvelle promotion" },
      publications: r.publications,
    });
    expect(next.status).toBe("pending_review");
  });
});
