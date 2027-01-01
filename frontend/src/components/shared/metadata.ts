export function pageMeta(title: string, description: string) {
  return {
    meta: [
      { title: `${title} | Copilot Pro` },
      { name: "description", content: description },
      { property: "og:title", content: `${title} | Copilot Pro` },
      { property: "og:description", content: description },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  };
}
