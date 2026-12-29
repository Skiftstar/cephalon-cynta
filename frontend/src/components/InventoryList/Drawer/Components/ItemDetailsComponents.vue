<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { getOwnedCount } from "@/util/itemUtil";
import { computed } from "vue";
import ComponentCard from "./ComponentCard/ComponentCard.vue";

const props = defineProps<{
  item: Item;
}>();

// resources have their own section
const parts = computed(() =>
  props.item.components.filter((c) => c.kind !== "resource"),
);
const ownedParts = computed(() =>
  parts.value.filter((c) => getOwnedCount(props.item, c) >= c.count),
);
</script>

<template>
  <template v-if="parts.length">
    <div class="flex flex-row items-baseline border-b border-gray-700">
      <span class="text-xl font-bold">Components</span>
      <span class="text-muted ml-auto"
        >{{ ownedParts.length }}/{{ parts.length }} owned</span
      >
    </div>
    <div class="flex flex-col gap-2">
      <ComponentCard
        v-for="component in parts"
        :key="`${item.key}-${component.id}`"
        :item="item"
        :component="component"
      />
    </div>
  </template>
</template>
