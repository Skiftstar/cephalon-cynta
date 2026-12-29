<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";

defineProps<{
  build: Build;
}>();
</script>

<template>
  <input
    ref="inputEl"
    type="text"
    aria-label="Search items"
    class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0 flex-1
      items-center gap-2 rounded border border-gray-700 p-2 outline-none"
    placeholder="Build Name..."
    v-model="build.name"
  />
</template>
