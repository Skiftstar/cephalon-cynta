<script setup lang="ts">
import Popup from "./components/Popup.vue";
import IconBell from "@/components/icons/IconBell.vue";
import IconBellRing from "@/components/icons/IconBellRing.vue";
import type { InvasionInfo } from "@/util/invasionApi";
import { checkForAndSendInvasionNotifs } from "@/util/invasionUtil";
import { ref, watch } from "vue";
import InvasionNotificationManager from "./components/InvasionNotificationManager.vue";
import RefreshButton from "./components/RefreshButton.vue";
import SingleInvasionDisplay from "./components/SingleInvasionDisplay.vue";

const props = defineProps<{
  errorCode: number | undefined;
  invasionInfos: InvasionInfo[];
  timerMinutes: number;
  timerSeconds: number;
  isRefreshing: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
}>();

const isModalOpen = ref(false);
const selectedNotificationFilters = ref<string[]>(
  JSON.parse(localStorage.getItem("cynta_invasion_filters") || "[]"),
);

watch(
  () => props.invasionInfos,
  (infos) =>
    checkForAndSendInvasionNotifs(infos, selectedNotificationFilters.value),
  { immediate: true },
);

const handleSelectionChange = (vals: string[]) => {
  selectedNotificationFilters.value = vals;
  localStorage.setItem("cynta_invasion_filters", JSON.stringify(vals));
};
</script>

<template>
  <div class="flex flex-1 flex-col">
    <Popup
      :is-open="isModalOpen"
      title="Invasion Notifications"
      @close="isModalOpen = false"
    >
      <InvasionNotificationManager
        :selected-filters="selectedNotificationFilters"
        @selection-change="handleSelectionChange"
      />
    </Popup>
    <div class="flex flex-1 flex-col gap-2 p-5">
      <!-- Always rendered, so the refresh button stays reachable on errors -->
      <div class="flex items-center gap-1 text-2xl font-bold">
        <div>Invasions</div>
        <IconBell
          v-if="selectedNotificationFilters.length === 0"
          class="size-5 cursor-pointer"
          @click="isModalOpen = true"
        />
        <IconBellRing
          v-else
          class="size-5 cursor-pointer"
          @click="isModalOpen = true"
        />
        <RefreshButton
          class="ml-auto"
          :timer-minutes="timerMinutes"
          :timer-seconds="timerSeconds"
          :is-refreshing="isRefreshing"
          @refresh="emit('refresh')"
        />
      </div>
      <div
        v-if="errorCode"
        class="flex flex-1 flex-col items-center justify-center text-lg"
      >
        Error: {{ errorCode }}
        <div v-if="errorCode === 404">Is the API down?</div>
      </div>
      <div
        v-else
        class="grid grid-cols-[repeat(auto-fit,minmax(500px,1fr))] gap-5
          transition-all duration-500"
      >
        <div
          v-for="(info, index) in invasionInfos.filter(
            (info) => !info.completed,
          )"
          :key="`invasion-${index}`"
          class="animate-entry [animation-delay:calc(var(--i,0)*0.1s)]"
          :style="{ '--i': index }"
        >
          <SingleInvasionDisplay :info="info" />
        </div>
      </div>
    </div>
  </div>
</template>
