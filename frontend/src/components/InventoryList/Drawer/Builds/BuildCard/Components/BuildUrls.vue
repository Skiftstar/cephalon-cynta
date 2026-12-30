<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";
import { BASE_URL } from "@/util/api";
import { computed } from "vue";

const props = defineProps<{
  build: Build;
}>();
</script>

<template>
  <div class="flex flex-col gap-2">
    <span class="text-muted text-[12px] font-bold">Links</span>
    <div>
      <a
        v-for="link in build.links"
        :href="link.url"
        target="_blank"
        rel="noopener"
        class="text-highlight self-start text-[14px] underline
          underline-offset-2"
      >
        {{ link.label }} ↗
      </a>
    </div>
    <div class="flex flex-row gap-2">
      <input
        type="text"
        aria-label="Search items"
        class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0
          flex-1 items-center gap-2 rounded border border-gray-700 p-2
          outline-none"
        placeholder="Label..."
      />
      <input
        type="text"
        aria-label="Search items"
        class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0
          flex-1 items-center gap-2 rounded border border-gray-700 p-2
          outline-none"
        placeholder="https://..."
      />

      <button
        class="hover:bg-abyss-bg cursor-pointer border border-gray-700 bg-black
          px-2"
      >
        Add Link
      </button>
    </div>
  </div>
</template>
