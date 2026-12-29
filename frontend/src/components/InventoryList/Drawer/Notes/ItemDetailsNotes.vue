<script setup lang="ts">
import type { Item } from "@/types/Inventory";

defineProps<{
  item: Item;
}>();
</script>

<template>
  <span class="border-b border-gray-700 text-xl font-bold">Notes</span>

  <textarea
    class="bg-abyss-bg focus-within:border-highlight h-38 rounded border
      border-gray-700 p-2 outline-none"
    placeholder="Notes..."
    v-model="item.inv.notes"
  />
</template>
