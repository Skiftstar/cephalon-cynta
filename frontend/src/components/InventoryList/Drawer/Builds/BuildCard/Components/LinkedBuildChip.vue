<script setup lang="ts">
import type { BuildTags, Item } from "@/types/Inventory";
import { BASE_URL } from "@/util/api";
import { capitalize, computed, inject } from "vue";

const props = defineProps<{
  itemKey: string;
  buildId: string;
  inv: Item[];
  removable?: boolean;
}>();

const emit = defineEmits<{
  remove: [];
}>();

// provided by InventoryView
const selectItem = inject<(item: Item) => void>("selectItem");

const tiers = ["levelcap", "icebind", "sp"];

const item = computed(() => props.inv.find((i) => i.key === props.itemKey));
// undefined if the linked build has been deleted
const build = computed(() =>
  item.value?.inv.builds.find((b) => b.id === props.buildId),
);
const highestTier = computed(() =>
  tiers.find((t) => build.value?.tags[t as keyof BuildTags]),
);
</script>

<template>
  <div
    class="flex max-w-full flex-row items-center gap-2 rounded border
      border-gray-700 bg-black px-2 py-1"
  >
    <img
      v-if="item?.image"
      :src="`${BASE_URL}/img/${item.image}`"
      :alt="item.name"
      class="size-6 object-contain"
      draggable="false"
    />
    <button
      class="enabled:hover:text-highlight truncate text-[14px]
        enabled:cursor-pointer"
      :disabled="!item"
      @click="item && selectItem?.(item)"
    >
      {{ item?.name ?? itemKey }} ·
      <template v-if="build">{{ build.name }}</template>
      <i v-else>deleted build</i>
    </button>
    <span
      v-if="highestTier"
      class="bg-abyss-bg rounded-xs px-1"
      :style="{
        color: `var(--color-${highestTier})`,
        border: `1px solid var(--color-${highestTier})`,
      }"
    >
      {{ capitalize(highestTier) }}
    </span>
    <button
      v-if="removable"
      aria-label="Remove link"
      class="text-muted cursor-pointer hover:text-red-500"
      @click="emit('remove')"
    >
      ×
    </button>
  </div>
</template>
