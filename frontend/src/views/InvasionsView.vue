<script setup lang="ts">
import InvasionsDataDisplay from "@/components/Invasions/InvasionsDataDisplay.vue";
import {
  fetchItems,
  getInvasionStatus,
  type InvasionInfo,
} from "@/util/invasionApi";
import { computed, onMounted, onUnmounted, ref } from "vue";

// this is so we dont get the inv prop from App.vue, just for cleanliness tbh
defineOptions({ inheritAttrs: false });

const intervalMs = 5 * 60 * 1000;
const nextRun = ref(Date.now() + intervalMs);
const timeLeft = ref(intervalMs);
const invasionInfos = ref<InvasionInfo[]>([]);
const errorCode = ref<undefined | number>(undefined);
const isRefreshing = ref(false);

const refreshInvasionData = async () => {
  if (isRefreshing.value) return;
  isRefreshing.value = true;

  try {
    await fetchItems();
    const info = await getInvasionStatus();

    if (typeof info === "number") {
      errorCode.value = info;
      invasionInfos.value = [];
    } else {
      invasionInfos.value = info;
      errorCode.value = undefined;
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

let interval: ReturnType<typeof setInterval> | undefined;
onMounted(() => {
  refreshInvasionData();
  interval = setInterval(tick, 250);
});
onUnmounted(() => clearInterval(interval));

const minutes = computed(() =>
  Math.floor(Math.max(0, timeLeft.value) / 1000 / 60),
);
const seconds = computed(() =>
  Math.floor((Math.max(0, timeLeft.value) / 1000) % 60),
);
</script>

<template>
  <div class="flex flex-col text-lg leading-[normal]">
    <InvasionsDataDisplay
      :error-code="errorCode"
      :invasion-infos="invasionInfos"
      :timer-minutes="minutes"
      :timer-seconds="seconds"
      :is-refreshing="isRefreshing"
      @refresh="refreshInvasionData"
    />
  </div>
</template>
