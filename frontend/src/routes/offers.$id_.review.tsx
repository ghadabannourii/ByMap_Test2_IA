import { createFileRoute } from "@tanstack/react-router";
import { OfferReview } from "@/features/offers/pages/offer-review";
import { pageMeta } from "@/components/shared/metadata";
export const Route = createFileRoute("/offers/$id_/review")({
  head: () =>
    pageMeta(
      "Relire mon offre",
      "Relisez et modifiez votre proposition avant de valider votre offre.",
    ),
  component: OfferReview,
});
