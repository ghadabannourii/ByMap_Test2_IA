import type { OfferGenerationInput, OfferGenerationResponse, GeneratedOffer } from "../types";

export function analyzeOffer(offer: GeneratedOffer) {
  const missing_fields = [
    !offer.title.trim() && "Titre",
    offer.products.filter((p) => p.trim()).length === 0 && "Produits",
    offer.price === null && "Prix",
    !offer.start_date && "Date de début",
    !offer.end_date && "Date de fin",
    offer.conditions.filter((c) => c.trim()).length === 0 && "Conditions",
  ].filter((v): v is string => Boolean(v));
  const warnings: string[] = [];
  if (/meilleur|garanti|imbattable|100\s*%/i.test(`${offer.title} ${offer.conditions.join(" ")}`))
    warnings.push("Une promesse absolue mérite une vérification avant de partager cette offre.");
  if (offer.start_date && offer.end_date && offer.end_date < offer.start_date)
    warnings.push("La date de fin doit être postérieure ou égale à la date de début.");
  if (offer.price !== null && (!Number.isFinite(offer.price) || offer.price < 0))
    warnings.push("Le prix doit être un nombre positif ou égal à zéro.");
  return { missing_fields, warnings };
}
function explicitDates(text: string): string[] {
  return [...text.matchAll(/\b(\d{4}-\d{2}-\d{2})\b/g)]
    .map((m) => m[1] ?? "")
    .filter((s) => {
      const d = new Date(s);
      return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s;
    });
}
export function buildGeneration(input: OfferGenerationInput): OfferGenerationResponse {
  const text = input.description.trim();
  const priceMatch = text.match(/(\d+(?:[.,]\d+)?)\s*(?:dt|tnd|dinars?)\b/i);
  const discount =
    text.match(/\d+\s*%/)?.[0] ??
    (/2\s*achet[ée]es?.*1\s*offerte?/i.test(text) ? "2 achetées, 1 offerte" : null);
  const dates = explicitDates(text);
  const products = text
    .split(/[,;\n]/)
    .map((t) => t.trim())
    .filter((t) => t && !/^(du |au |à |a \d|\d{4}-|conditions|\d+\s*%|\d+\s*achet)/i.test(t))
    .slice(0, 3);
  const offer: GeneratedOffer = {
    title: text.split(/[.\n]/)[0]?.slice(0, 100) || "Nouvelle promotion",
    products,
    price: priceMatch?.[1] ? Number(priceMatch[1].replace(",", ".")) : null,
    discount,
    start_date: dates[0] ?? null,
    end_date: dates[1] ?? null,
    conditions: [],
  };
  const priceText = offer.price === null ? "" : ` • ${offer.price} TND`;
  return {
    offer,
    publications: {
      fr: `Une belle occasion chez ${input.business_name} !\n\n${text}\n\n📍 ${input.city}${priceText}\nRendez-nous visite pour en profiter.\n\n#BonPlan #CommerceLocal #Tunisie`,
      ar: `عرض جديد في ${input.business_name}!\n\n${text}\n\n📍 ${input.city}${priceText}\nمرحبا بكم في متجرنا.\n\n#عروض #تونس`,
      derja: `Famma offre jdida 3and ${input.business_name} ! 🌿\n\n${text}\n\n📍 ${input.city}${priceText}\nMar7be bikom, na9rawkom !\n\n#BonPlan #Tounes`,
    },
    ...analyzeOffer(offer),
    status: "pending_review",
  };
}
export function canApprove(offer: GeneratedOffer) {
  const analysis = analyzeOffer(offer);
  return analysis.missing_fields.length === 0 && analysis.warnings.length === 0;
}
