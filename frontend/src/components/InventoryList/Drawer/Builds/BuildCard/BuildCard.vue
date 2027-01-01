<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";
import { ref } from "vue";
import BuildName from "./Components/BuildName.vue";
import TierSelection from "./Components/TierSelection.vue";
import Screenshots from "./Components/BuildScreenshots.vue";
import BuildNotes from "./Components/BuildNotes.vue";
import BuildUrls from "./Components/BuildUrls.vue";
import LinkedBuilds from "./Components/LinkedBuilds.vue";

const props = defineProps<{
  build: Build;
  inv: Item[];
}>();

const emit = defineEmits<{
  update: [changes: Partial<Build>];
  delete: [];
  uploadScreenshots: [files: File[]];
  deleteScreenshot: [screenshot: string];
}>();

const isOpen = ref(false);

const updateBuild = (changes: Partial<Build>) => emit("update", changes);

const deleteBuild = () => {
  if (!confirm(`Delete build "${props.build.name}"?`)) return;

  emit("delete");
};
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
        <BuildName :build="build" @update="updateBuild" />
        <button
          class="hover:bg-abyss-bg cursor-pointer border border-gray-700
            bg-black px-2 hover:text-red-500"
          @click="deleteBuild"
        >
          Delete build
        </button>
      </div>
      <TierSelection :build="build" @update="updateBuild" />
      <Screenshots
        :build="build"
        @upload="(files) => emit('uploadScreenshots', files)"
        @delete="(screenshot) => emit('deleteScreenshot', screenshot)"
      />
      <BuildNotes :build="build" @update="updateBuild" />
      <BuildUrls :build="build" @update="updateBuild" />
      <LinkedBuilds :build="build" :inv="inv" @update="updateBuild" />
    </div>
  </div>
</template>
