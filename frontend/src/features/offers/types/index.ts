export interface OfferGenerationInput {
  business_name: string;
  category: string;
  city: string;
  description: string;
}
export interface GeneratedOffer {
  title: string;
  products: string[];
  price: number | null;
  discount: string | null;
  start_date: string | null;
  end_date: string | null;
  conditions: string[];
}
export interface Publications {
  fr: string;
  ar: string;
  derja: string;
}
export type OfferStatus = "draft" | "pending_review" | "approved";
export interface OfferGenerationResponse {
  offer: GeneratedOffer;
  publications: Publications;
  missing_fields: string[];
  warnings: string[];
  status: OfferStatus;
}
export interface OfferRecord extends OfferGenerationResponse {
  id: string;
  business: OfferGenerationInput;
  created_at: string;
  updated_at: string;
  history: { label: string; date: string }[];
}
export const categories = [
  "Restaurant",
  "Pizzeria",
  "Café",
  "Prêt-à-porter",
  "Librairie",
  "Épicerie",
  "Beauté & bien-être",
  "Autre",
];
export const cities = [
  "Tunis",
  "Sousse",
  "Sfax",
  "Ariana",
  "Monastir",
  "Sidi Bouzid",
  "Nabeul",
  "Bizerte",
];
export const statusLabels: Record<OfferStatus, string> = {
  draft: "Brouillon",
  pending_review: "À valider",
  approved: "Validée",
};
