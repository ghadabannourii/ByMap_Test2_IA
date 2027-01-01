import { createFileRoute } from "@tanstack/react-router";
import { SettingsPage } from "@/features/settings/settings-page";
import { pageMeta } from "@/components/shared/metadata";
export const Route = createFileRoute("/settings")({
  head: () =>
    pageMeta(
      "Paramètres",
      "Personnalisez votre profil de commerce et vos préférences Copilot Pro.",
    ),
  component: SettingsPage,
});
