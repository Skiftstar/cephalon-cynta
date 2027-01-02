<script setup lang="ts">
import InvasionsDataDisplay from "@/components/Invasions/InvasionsDataDisplay.vue";
import { useInvasions } from "@/composables/useInvasions";

// this is so we dont get the inv prop from App.vue, just for cleanliness tbh
defineOptions({ inheritAttrs: false });

const {
  invasionInfos,
  errorCode,
  isRefreshing,
  timerMinutes,
  timerSeconds,
  notificationFilters,
  setNotificationFilters,
  refreshInvasionData,
} = useInvasions();
</script>

<template>
  <div class="flex flex-col text-lg leading-[normal]">
    <InvasionsDataDisplay
      :error-code="errorCode"
      :invasion-infos="invasionInfos"
      :timer-minutes="timerMinutes"
      :timer-seconds="timerSeconds"
      :is-refreshing="isRefreshing"
      :notification-filters="notificationFilters"
      @refresh="refreshInvasionData"
      @filters-change="setNotificationFilters"
    />
  </div>
</template>
