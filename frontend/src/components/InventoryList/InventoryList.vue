<script setup lang="ts">
import { ref } from "vue";
import InventoryListItem from "./InventoryListItem/InventoryListItem.vue";
import type { Item } from "@/types/Inventory";

const props = defineProps<{
  activeStatusFilters: string[];
  searchQuery: string;
  inv: Item[];
}>();

const emit = defineEmits<{
  select: [item: Item];
}>();
</script>

<template>
  <div
    class="grid grid-cols-[repeat(auto-fill,minmax(160px,1fr))] gap-2 px-6 py-2"
  >
    <InventoryListItem
      @click="emit('select', item)"
      v-for="item in inv"
      :key="item.name"
      :item="item"
    />
  </div>
</template>
