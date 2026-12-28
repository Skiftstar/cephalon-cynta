<script setup lang="ts">
import type { Ref } from "vue";
import StatusFilterSelector from "./StatusFilterSelector/StatusFilterSelector.vue";
import Searchbar from "@/components/General/Searchbar.vue";

const props = defineProps<{
  possibleFilters: string[];
}>();
const activeFilters = defineModel<string[]>("activeFilters", {
  required: true,
});
const searchQuery = defineModel<string>("searchQuery", { default: "" });
</script>

<template>
  <div class="flex flex-col gap-2 border-b border-gray-700 px-4 py-2">
    <Searchbar v-model:search-query="searchQuery" />
    <StatusFilterSelector
      :possible-filters="possibleFilters"
      v-model:active-filters="activeFilters"
    />
  </div>
</template>
