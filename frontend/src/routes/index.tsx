import { createFileRoute } from "@tanstack/react-router";
import { Dashboard } from "@/features/dashboard/dashboard";
import { pageMeta } from "@/components/shared/metadata";
export const Route = createFileRoute("/")({
  head: () =>
    pageMeta(
      "Vue d’ensemble",
      "Donnez vie à vos idées promotionnelles et faites rayonner votre commerce avec Copilot Pro.",
    ),
  component: Dashboard,
});
