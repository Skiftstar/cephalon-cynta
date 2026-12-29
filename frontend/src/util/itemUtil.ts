import type { Component, Item } from "@/types/Inventory";

const VARIANTS = { kuva: /\bkuva\b/i, tenet: /\btenet\b/i, coda: /\bcoda\b/i };

export const getVariantOf = (item: Item) => {
  if (item.prime) return "prime";
  for (const [v, re] of Object.entries(VARIANTS))
    if (re.test(item.name)) return v;
  return "normal";
};

// parts are stored as either a boolean (all/none) or the number owned
export const getOwnedCount = (item: Item, component: Component) => {
  const owned = item.inv.parts[component.id];
  if (owned === true) return component.count;
  return Math.min(Number(owned) || 0, component.count);
};
