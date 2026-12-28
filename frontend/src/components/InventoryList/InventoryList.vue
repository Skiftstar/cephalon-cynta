<script setup lang="ts">
import InventoryListItem from "./InventoryListItem/InventoryListItem.vue";
import type { Item } from "@/types/Inventory";

const props = defineProps<{
  activeStatusFilters: string[];
  searchQuery: string;
  inv: Item[];
}>();
</script>

<template>
  <div
    class="grid grid-cols-[repeat(auto-fill,minmax(160px,1fr))] gap-2 px-4 py-2"
  >
    <InventoryListItem
      v-for="item in inv.filter(
        (i) =>
          activeStatusFilters.includes(i.inv.status) &&
          i.name.toLowerCase().includes(searchQuery.toLowerCase()),
      )"
      :key="item.name"
      :item="item"
    />
  </div>
</template>
