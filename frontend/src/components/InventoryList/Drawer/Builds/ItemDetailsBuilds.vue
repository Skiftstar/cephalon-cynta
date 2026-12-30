<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import BuildCard from "./BuildCard/BuildCard.vue";

defineProps<{
  item: Item;
  inv: Item[];
}>();
</script>

<template>
  <span class="border-b border-gray-700 text-xl font-bold">Builds</span>

  <div v-if="item.inv.builds.length === 0">
    <span class="text-muted">No builds yet</span>
  </div>
  <div v-else class="flex flex-col gap-2">
    <BuildCard
      v-for="build in item.inv.builds"
      :key="build.id"
      :build="build"
      :inv="inv"
    />
  </div>
</template>
