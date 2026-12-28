import type { Item } from "@/types/Inventory";

const VARIANTS = { kuva: /\bkuva\b/i, tenet: /\btenet\b/i, coda: /\bcoda\b/i };

export const getVariantOf = (item: Item) => {
  if (item.prime) return "prime";
  for (const [v, re] of Object.entries(VARIANTS))
    if (re.test(item.name)) return v;
  return "normal";
};
