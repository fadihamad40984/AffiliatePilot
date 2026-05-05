export type DiscoveryCategory = {
  id: string;
  label: string;
  aliases: string[];
};

export const DISCOVERY_CATEGORIES: DiscoveryCategory[] = [
  {
    id: "fitness-coaches",
    label: "Fitness Coaches",
    aliases: ["fitness", "fitness coaches", "personal trainers", "workout", "gym", "strength training"],
  },
  {
    id: "real-estate-investing",
    label: "Real Estate Investing",
    aliases: ["real estate", "real estate investing", "rental property", "landlords", "property investing"],
  },
  {
    id: "beauty-creators",
    label: "Beauty Creators",
    aliases: ["beauty", "beauty creators", "skincare", "makeup", "cosmetics"],
  },
  {
    id: "ai-automation",
    label: "AI Automation",
    aliases: ["ai", "ai automation", "automation", "chatgpt", "no code", "workflow automation"],
  },
  {
    id: "personal-finance",
    label: "Personal Finance",
    aliases: ["finance", "personal finance", "budgeting", "investing", "money"],
  },
  {
    id: "home-services",
    label: "Home Services",
    aliases: ["home services", "contractors", "cleaning", "landscaping", "window cleaning", "roofing"],
  },
  {
    id: "cooking-channels",
    label: "Cooking Channels",
    aliases: ["cooking", "food", "meal prep", "recipes", "chef"],
  },
  {
    id: "travel-creators",
    label: "Travel Creators",
    aliases: ["travel", "travel creators", "hotels", "tourism", "destinations"],
  },
];

export function resolveDiscoveryCategory(query: string): DiscoveryCategory | undefined {
  const normalized = query.trim().toLowerCase();

  if (!normalized) return undefined;

  return DISCOVERY_CATEGORIES.find((category) =>
    category.aliases.some((alias) => {
      const normalizedAlias = alias.toLowerCase();

      if (normalized === normalizedAlias) return true;

      if (normalizedAlias === "ai") {
        return normalized.split(/\s+/).includes("ai");
      }

      return normalized.includes(normalizedAlias);
    })
  );
}
