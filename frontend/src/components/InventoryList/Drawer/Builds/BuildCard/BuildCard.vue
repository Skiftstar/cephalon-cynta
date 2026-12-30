<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";
import { ref } from "vue";
import BuildName from "./Components/BuildName.vue";
import TierSelection from "./Components/TierSelection.vue";
import Screenshots from "./Components/BuildScreenshots.vue";
import BuildNotes from "./Components/BuildNotes.vue";
import BuildUrls from "./Components/BuildUrls.vue";
import LinkedBuilds from "./Components/LinkedBuilds.vue";

defineProps<{
  build: Build;
  inv: Item[];
}>();

const isOpen = ref(false);
</script>

<template>
  <div
    class="bg-abyss-bg flex flex-col divide-y divide-gray-700 border
      border-gray-700"
  >
    <div class="cursor-pointer p-2 text-[14px]" @click="isOpen = !isOpen">
      <span class="w-full font-bold select-none">{{
        `${isOpen ? "▾" : "▸"} ${build.name} `
      }}</span>
    </div>

    <div v-if="isOpen" class="flex flex-col gap-3 p-2">
      <div class="flex flex-row gap-2">
        <BuildName :build="build" />
        <button
          class="hover:bg-abyss-bg cursor-pointer border border-gray-700
            bg-black px-2 hover:text-red-500"
        >
          Delete build
        </button>
      </div>
      <TierSelection :build="build" />
      <Screenshots :build="build" />
      <BuildNotes :build="build" />
      <BuildUrls :build="build" />
      <LinkedBuilds :build="build" :inv="inv" />
    </div>
  </div>
</template>
