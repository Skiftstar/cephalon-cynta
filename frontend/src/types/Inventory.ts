export type Item = {
  bpCost: number | null;
  buildPrice: number;
  buildTime: number; // in seconds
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
  released: string; //date string
  tradable: boolean;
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
export type Build = {};

export type Component = {};

export type Drop = {};
