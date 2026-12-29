<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";
import { BASE_URL } from "@/util/api";
import { computed } from "vue";

const props = defineProps<{
  build: Build;
}>();

const screenshotUrls = computed(() =>
  props.build.screenshots.map((link) => `${BASE_URL}/uploads/${link}`),
);
</script>

<template>
  <div class="flex flex-col gap-2">
    <div>
      <img
        v-for="link in screenshotUrls"
        :src="link"
        alt="Screenshot of Build"
        class="max-h-100 p-3"
        draggable="false"
      />
    </div>
    <button
      class="text-muted hover:border-muted cursor-pointer rounded border
        border-dashed border-gray-700 p-2 text-[12px]"
    >
      Add screenshot (Click or Paste)
    </button>
  </div>
</template>
