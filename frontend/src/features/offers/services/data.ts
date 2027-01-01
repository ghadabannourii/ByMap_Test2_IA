import type { OfferRecord, OfferStatus } from "../types";
import { analyzeOffer } from "./generation";
const examples: {
  name: string;
  city: string;
  category: string;
  title: string;
  status: OfferStatus;
  price: number;
}[] = [
  {
    name: "Pizza House",
    city: "Tunis",
    category: "Pizzeria",
    title: "Deux pizzas achetées, la troisième offerte",
    status: "pending_review",
    price: 24,
  },
  {
    name: "Style Avenue",
    city: "Sousse",
    category: "Prêt-à-porter",
    title: "Un nouveau look, à prix tout doux",
    status: "approved",
    price: 65,
  },
  {
    name: "Café Medina",
    city: "Sidi Bouzid",
    category: "Café",
    title: "Votre pause café a du bon",
    status: "approved",
    price: 8,
  },
  {
    name: "Librairie El Kitab",
    city: "Ariana",
    category: "Librairie",
    title: "Une nouvelle page à petit prix",
    status: "draft",
    price: 18,
  },
  {
    name: "Délices du Centre",
    city: "Monastir",
    category: "Restaurant",
    title: "Le menu du midi qui fait plaisir",
    status: "pending_review",
    price: 22,
  },
  {
    name: "Maison Jasmin",
    city: "Nabeul",
    category: "Beauté & bien-être",
    title: "Un moment rien que pour vous",
    status: "approved",
    price: 45,
  },
  {
    name: "Épicerie du Soleil",
    city: "Sfax",
    category: "Épicerie",
    title: "Le panier de la semaine à prix spécial",
    status: "draft",
    price: 30,
  },
  {
    name: "La Table Verte",
    city: "Tunis",
    category: "Restaurant",
    title: "Découvrez notre brunch du dimanche",
    status: "pending_review",
    price: 35,
  },
];
export function initialOffers(): OfferRecord[] {
  return examples.map((e, i) => {
    const date = `2027-01-${String(1).padStart(2, "0")}T${String(11 - i).padStart(2, "0")}:00:00.000Z`;
    const offer = {
      title: e.title,
      products: [e.category === "Pizzeria" ? "Pizza thon" : e.title],
      price: e.status === "draft" ? null : e.price,
      discount: i === 1 ? "20 %" : i === 0 ? "2 achetées, 1 offerte" : null,
      start_date: "2027-01-02",
      end_date: e.status === "draft" ? null : "2027-01-10",
      conditions: [
        "Offre valable en magasin, dans la limite des stocks disponibles.",
        "Non cumulable avec d’autres promotions.",
      ],
    };
    return {
      id: `offre-${i + 1}`,
      business: { business_name: e.name, category: e.category, city: e.city, description: e.title },
      offer,
      publications: {
        fr: `Une belle occasion chez ${e.name} ! 🌿\n\n${e.title}${offer.discount ? ` : ${offer.discount}` : ""}.\n${e.price} TND • Du 2 au 10 janvier 2027.\n\n📍 ${e.city}\nOn vous attend !\n\n#BonPlan #Tunisie #CommerceLocal`,
        ar: `عرض خاص في ${e.name} 🌿\n\nاكتشفوا عرضنا الجديد بسعر ${e.price} دينار.\nمن 2 إلى 10 جانفي 2027.\n\n📍 ${e.city}\nمرحبا بكم!\n\n#عروض #تونس`,
        derja: `Famma bon plan 3and ${e.name} ! 🌿\n\n${e.title} — ${e.price} DT bark !\nMen 2 lel 10 janvier.\n\n📍 ${e.city}\nMar7be bikom !\n\n#Tounes #BonPlan`,
      },
      ...analyzeOffer(offer),
      status: e.status,
      created_at: date,
      updated_at: date,
      history: [
        { label: "Offre générée", date },
        ...(e.status === "approved" ? [{ label: "Offre validée", date }] : []),
      ],
    };
  });
}
