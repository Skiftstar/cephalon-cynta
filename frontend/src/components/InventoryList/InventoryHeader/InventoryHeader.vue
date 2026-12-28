<script setup lang="ts">
import type { Ref } from "vue";
import StatusFilterSelector from "./Filters/StatusFilterSelector.vue";
import Searchbar from "@/components/General/Searchbar.vue";
import CategoryFilter from "./Filters/CategoryFilter.vue";
import VariantFilter from "./Filters/VariantFilter.vue";
import WishlistFilter from "./Filters/WishlistFilter.vue";
import BuildFilter from "./Filters/BuildFilter.vue";
import InventoryListSort from "./Sort/InventoryListSort.vue";

const props = defineProps<{
  possibleFilters: string[];
  totalItemCount: number;
  filteredItemCount: number;
}>();
const activeFilters = defineModel<string[]>("activeFilters", {
  required: true,
});
const searchQuery = defineModel<string>("searchQuery", { default: "" });
const categoryFilter = defineModel<string>("categoryFilter", { default: "" });
const variantFilter = defineModel<string>("variantFilter", { default: "" });
const wishlistFilter = defineModel<string>("wishlistFilter", { default: "" });
const buildFilter = defineModel<string>("buildFilter", { default: "" });
const sortFilter = defineModel<string>("sortFilter", { default: "" });
</script>

<template>
  <div class="flex flex-col gap-2 border-b border-gray-700 px-6 py-2">
    <Searchbar v-model:search-query="searchQuery" />
    <StatusFilterSelector
      :possible-filters="possibleFilters"
      v-model:active-filters="activeFilters"
    />
    <div class="flex flex-row gap-2">
      <CategoryFilter v-model="categoryFilter" />
      <VariantFilter v-model="variantFilter" />
      <WishlistFilter v-model="wishlistFilter" />
      <BuildFilter v-model="buildFilter" />
    </div>
    <div class="flex flex-row items-center">
      <span class="text-muted"
        >{{ filteredItemCount }} of {{ totalItemCount }} items</span
      >
      <InventoryListSort class="ml-auto" v-model="sortFilter" />
    </div>
  </div>
</template>
