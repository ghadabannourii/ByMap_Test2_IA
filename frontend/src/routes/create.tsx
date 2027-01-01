import { createFileRoute } from "@tanstack/react-router";
import { CreateOffer } from "@/features/offers/pages/create-offer";
import { pageMeta } from "@/components/shared/metadata";
export const Route = createFileRoute("/create")({
  head: () =>
    pageMeta(
      "Créer une offre",
      "Transformez votre description en une offre structurée et des publications multilingues.",
    ),
  component: CreateOffer,
});
