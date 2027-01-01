import { createFileRoute } from "@tanstack/react-router";
import { OfferDetails } from "@/features/offers/pages/offer-details";
import { pageMeta } from "@/components/shared/metadata";
export const Route = createFileRoute("/offers/$id")({
  head: () =>
    pageMeta(
      "Détails de l’offre",
      "Les informations, publications multilingues et historique de validation de votre offre.",
    ),
  component: OfferDetails,
});
