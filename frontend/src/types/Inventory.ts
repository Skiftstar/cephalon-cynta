export type Item = {
  bpCost: number | null;
  buildPrice: number | null;
  buildTime: number | null; // in seconds
  category: string;
  components: Component[];
  description: string;
  drops: Drop[];
  image: string;
  inv: ItemInvInfo;
  key: string;
  marketCost: number | null;
  mr: number;
  name: string;
  prime: boolean;
  released: string | null; //date string
  tradable: boolean | null;
  type: string;
  vaulted: boolean;
  wiki: string;
};

export type ItemInvInfo = {
  builds: Build[];
  notes: string;
  parts: {
    [id: string]: boolean | number;
  };
  planned: boolean;
  priority: number;
  status: Status;
  updated: string; //date string
  wishlist: boolean;
};

export type Status = (typeof Status)[keyof typeof Status];

export const Status = {
  done: "done",
  unfinished: "unfinished",
  not_owned: "not_owned",
  unknown: "unknown",
} as const;

//TODO: these
export type Build = {
  id: string;
  name: string;
  notes: string;
  tags: BuildTags;
  links: {
    url: string;
    label: string;
  }[];
  screenshots: string[];
  linked: {
    key: string;
    build: string;
  }[];
};

export type BuildTags = {
  sp: boolean;
  icebind: boolean;
  levelcap: boolean;
};

export type Component = {
  id: string;
  name: string;
  kind: "part" | "item" | "resource";
  itemKey: string | null; // only set if kind is "item"
  count: number;
  ducats: number | null;
  tradable: boolean | null;
  drops: Drop[];
};

export type Drop = {
  location: string;
  chance: number | null; // in percent
  rarity: string | null;
  relicVaulted?: boolean; // missing if not a (known) relic
};
