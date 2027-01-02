<script setup lang="ts">
import type { InvasionReward } from "@/util/invasionApi";
import { computed } from "vue";

const props = defineProps<{
  reward: InvasionReward;
  color: string;
}>();

const itemName = computed(() => {
  const reward = props.reward;
  if (reward.credits > 0) {
    return reward.credits + " Credits";
  } else if (reward.itemString) {
    return reward.itemString;
  } else if (reward.countedItems.length > 0) {
    return reward.countedItems
      .map((item) => `${item.key}${item.count > 1 ? ` (${item.count})` : ""}`)
      .join(", ");
  }
  return "";
});
</script>

<template>
  <div
    class="flex items-center justify-center rounded-t-sm px-2 pt-1 pb-1
      text-center"
    :class="color"
  >
    <span>{{ itemName }}</span>
  </div>
</template>
