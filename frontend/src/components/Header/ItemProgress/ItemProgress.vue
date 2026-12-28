<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { computed } from "vue";

const props = defineProps<{
  inv: Item[];
}>();

const invProgress = computed(() => {
  const itemsOfStatus = { done: 0, unfinished: 0, not_owned: 0, unknown: 0 };
  props.inv.forEach((i) => {
    itemsOfStatus[i.inv.status]++;
  });
  return itemsOfStatus;
});
</script>

<template>
  <div class="flex w-[33%] flex-col gap-1">
    <div class="text-muted flex gap-1">
      <span class="text-text! font-bold">{{ invProgress.done }}</span>
      <span>
        / {{ inv.length }} done · {{ invProgress.unfinished }} unfinished ·
        {{ invProgress.not_owned }} not owned ·
        {{ invProgress.unknown }} unknown</span
      >
      <span class="ml-auto"
        >{{ ((invProgress.done / inv.length) * 100).toFixed(0) }}%</span
      >
    </div>
    <div class="bg-abyss-bg flex h-2 w-full">
      <div
        :style="{
          width: `${(invProgress.done / inv.length) * 100}%`,
        }"
        class="bg-done"
      ></div>
      <div
        :style="{
          width: `${(invProgress.unfinished / inv.length) * 100}%`,
        }"
        class="bg-unfinished"
      ></div>
    </div>
  </div>
</template>
