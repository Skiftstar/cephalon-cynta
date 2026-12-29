<script setup lang="ts">
import type { BuildTags, Item } from "@/types/Inventory";
import { capitalize, computed } from "vue";

const props = defineProps<{
  item: Item;
}>();

const tiers = ["levelcap", "icebind", "sp"];

const highestTier = computed(() => {
  for (const tier of tiers) {
    for (const b of props.item.inv.builds) {
      if (b.tags[tier as keyof BuildTags] === true) {
        return tier;
      }
    }
  }

  return undefined;
});
</script>

<template>
  <div v-if="!highestTier" />
  <span
    v-else
    class="bg-abyss-bg rounded-xs px-1"
    :style="{
      color: `var(--color-${highestTier})`,
      border: `1px solid var(--color-${highestTier})`,
    }"
  >
    {{ capitalize(highestTier) }}
  </span>
</template>
