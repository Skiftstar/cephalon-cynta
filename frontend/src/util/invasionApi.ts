import { updateInvasionDrops } from "./invasionUtil";

export type InvasionReward = {
  thumbnail: string;
  items: string[];
  credits: number;
  countedItems: {
    count: number;
    type: string;
    key: string;
  }[];
  itemString: string;
};

export type InvasionInfo = {
  id: string;
  node: string;
  completed: boolean;
  attacker: {
    faction: string;
    reward: InvasionReward;
  };
  defender: {
    faction: string;
    reward: InvasionReward;
  };
  completion: number;
};

export let items: any[] = [];

export const getInvasionStatus: () => Promise<
  InvasionInfo[] | number
> = async () => {
  // artificial delay to give the sense of "loading"
  // complain at https://www.youtube.com/watch?v=XqhduyTnEM8 for giving me the idea
  const delay = new Promise((resolve) => setTimeout(resolve, 500));

  const [response] = await Promise.all([
    fetch("https://api.warframestat.us/pc/invasions").then((res) => res.json()),
    delay,
  ]);

  if (response.error) {
    return response.code;
  }

  return response;
};

export const fetchItems = async () => {
  // all invasion reward items are weapons, the full /items response is ~75 MB
  const res = await fetch(
    "https://api.warframestat.us/weapons?only=name,tags,components",
  );

  if (!res.ok) {
    const json = await res.json();
    throw new ApiError("Failed fetch", json, res.status);
  }

  const data = await res.json();
  items = data;
  updateInvasionDrops();
};

// Invasion rewards that are missing the "Invasion Reward" tag in the API
const untaggedInvasionWeapons = ["Dera Vandal"];

// Dual weapons list "Barrels" and "Receivers", invasions call them "Barrel" and "Receiver"
const toRewardName = (componentName: string) =>
  componentName.replace(/^(Barrel|Receiver)s$/, "$1");

export const getInvasionWeaponComponents = () => {
  const drops: string[] = items
    .filter(
      (item: any) =>
        item.tags?.includes("Invasion Reward") ||
        untaggedInvasionWeapons.includes(item.name),
    )
    .filter((item) => item.components && item.components.length > 0)
    .flatMap((item) => {
      return item.components.map(
        (comp: any) => `${item.name} ${toRewardName(comp.name)}`,
      );
    });
  return drops;
};

class ApiError extends Error {
  data: any;
  status: number;

  constructor(message: string, data: any, status: number) {
    super(message);
    this.name = "ApiError";
    this.data = data;
    this.status = status;

    // This is required in some environments to fix the prototype chain
    Object.setPrototypeOf(this, ApiError.prototype);
  }
}
