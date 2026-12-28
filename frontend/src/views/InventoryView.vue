<script setup lang="ts">
import InventoryHeader from "@/components/InventoryList/InventoryHeader/InventoryHeader.vue";
import InventoryList from "@/components/InventoryList/InventoryList.vue";
import type { Item } from "@/types/Inventory";
import { ref, watch } from "vue";

defineProps<{
  inv: Item[];
}>();

const getFiltersFromStorage = (): string[] => {
  try {
    return JSON.parse(localStorage.getItem("activeFilters") ?? "[]");
  } catch {
    return [];
  }
};

const statusFilters = ["done", "unfinished", "not_owned", "unknown"];

const activeFilters = ref<string[]>(getFiltersFromStorage());
const searchQuery = ref<string>("");

watch(activeFilters, (value) => {
  localStorage.setItem("activeFilters", JSON.stringify(value));
});
</script>

<template>
  <InventoryHeader
    :possible-filters="statusFilters"
    v-model:active-filters="activeFilters"
    v-model:searchQuery="searchQuery"
  />
  <InventoryList
    :active-status-filters="activeFilters"
    :search-query="searchQuery"
    :inv="inv"
  />
</template>
