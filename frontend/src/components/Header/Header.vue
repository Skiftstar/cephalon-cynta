<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, useRoute } from "vue-router";
import IconLogo from "../icons/IconLogo.vue";
import IconSwitch from "../icons/IconSwitch.vue";
import type { Metadata } from "@/types/Meta";
import type { Item } from "@/types/Inventory";
import { formatTimeAgo } from "@/util/formatUtil";
import ItemProgress from "./ItemProgress/ItemProgress.vue";

defineProps<{
  inv: Item[];
  meta: Metadata;
}>();

const route = useRoute();

const views = ["Arsenal", "Invasions"];
const nextView = computed(
  () => views[(views.indexOf(String(route.name)) + 1) % views.length]!,
);
</script>

<template>
  <div
    class="sticky top-0 z-10 flex flex-row items-center gap-4 border-b
      border-gray-700 bg-black px-6 py-4"
  >
    <div class="flex shrink-0 flex-row gap-1">
      <IconLogo class="text-logo w-6" />
      <div class="flex flex-col">
        <div class="flex items-center gap-1">
          <span class="font-bold">{{ route.name }}</span>
          <RouterLink
            :to="{ name: nextView }"
            :title="`Switch to ${nextView}`"
            :aria-label="`Switch to ${nextView}`"
            class="text-muted hover:text-highlight"
          >
            <IconSwitch class="size-4" />
          </RouterLink>
        </div>
        <span class="text-muted"
          >Data updated {{ formatTimeAgo(meta.fetched_at) }}</span
        >
      </div>
    </div>
    <ItemProgress :inv="inv" />
  </div>
</template>
