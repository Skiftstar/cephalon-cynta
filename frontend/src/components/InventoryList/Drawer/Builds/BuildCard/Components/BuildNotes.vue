<script setup lang="ts">
import type { Build } from "@/types/Inventory";

defineProps<{
  build: Build;
}>();
</script>

<template>
  <textarea
    class="bg-abyss-bg focus-within:border-highlight h-38 rounded border
      border-gray-700 p-2 outline-none"
    placeholder="Notes..."
    v-model="build.notes"
  />
</template>
