import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";
import { MyOffers } from "@/features/offers/pages/my-offers";
import { pageMeta } from "@/components/shared/metadata";

const offerSearchSchema = z.object({
  q: z.string().optional(),
  status: z.enum(["draft", "pending_review", "approved"]).optional(),
  category: z.string().optional(),
  city: z.string().optional(),
  sort: z.enum(["Plus récentes", "Plus anciennes", "Titre A–Z"]).optional(),
  page: z.number().int().positive().optional(),
});

export const Route = createFileRoute("/offers/")({
  validateSearch: offerSearchSchema,
  head: () =>
    pageMeta("Mes offres", "Retrouvez, filtrez et gérez toutes vos propositions promotionnelles."),
  component: MyOffers,
});
