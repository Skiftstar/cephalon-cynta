import {
  fetchItems,
  getInvasionStatus,
  items,
  type InvasionInfo,
} from "@/util/invasionApi";
import { checkForAndSendInvasionNotifs } from "@/util/invasionUtil";
import { computed, onMounted, onUnmounted, ref } from "vue";

const intervalMs = 5 * 60 * 1000;
const filtersKey = "cynta_invasion_filters";

// Outside of the composables, so App.vue and the invasions page share the same state
const nextRun = ref(Date.now() + intervalMs);
const timeLeft = ref(intervalMs);
const invasionInfos = ref<InvasionInfo[]>([]);
const errorCode = ref<undefined | number>(undefined);
const isRefreshing = ref(false);
const notificationFilters = ref<string[]>(
  JSON.parse(localStorage.getItem(filtersKey) || "[]"),
);

const timerMinutes = computed(() =>
  Math.floor(Math.max(0, timeLeft.value) / 1000 / 60),
);
const timerSeconds = computed(() =>
  Math.floor((Math.max(0, timeLeft.value) / 1000) % 60),
);

const setNotificationFilters = (filters: string[]) => {
  notificationFilters.value = filters;
  localStorage.setItem(filtersKey, JSON.stringify(filters));
};

const refreshInvasionData = async () => {
  if (isRefreshing.value) return;
  isRefreshing.value = true;

  try {
    // the possible rewards only change with game updates, once per page load is enough
    if (items.length === 0) await fetchItems();
    const info = await getInvasionStatus();

    if (typeof info === "number") {
      errorCode.value = info;
      invasionInfos.value = [];
    } else {
      invasionInfos.value = info;
      errorCode.value = undefined;
      checkForAndSendInvasionNotifs(info, notificationFilters.value);
    }
  } catch (e: any) {
    errorCode.value = e.status;
  } finally {
    // also on failure, otherwise every tick would start another refresh
    nextRun.value = Date.now() + intervalMs;
    timeLeft.value = intervalMs;
    isRefreshing.value = false;
  }
};

const tick = () => {
  const remaining = nextRun.value - Date.now();

  if (remaining <= 0) {
    refreshInvasionData();
  } else {
    timeLeft.value = remaining;
  }
};

export const useInvasions = () => ({
  invasionInfos,
  errorCode,
  isRefreshing,
  timerMinutes,
  timerSeconds,
  notificationFilters,
  setNotificationFilters,
  refreshInvasionData,
});

export const useInvasionPolling = () => {
  let interval: ReturnType<typeof setInterval> | undefined;

  onMounted(() => {
    refreshInvasionData();
    interval = setInterval(tick, 250);
  });
  onUnmounted(() => clearInterval(interval));
};
