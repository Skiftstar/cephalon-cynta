<script setup lang="ts">
import { useRoute } from "vue-router";
import IconLogo from "../icons/IconLogo.vue";
import type { Metadata } from "@/types/Meta";
import { computed } from "vue";
import type { Item } from "@/types/Inventory";
import ItemProgress from "./ItemProgress/ItemProgress.vue";

const props = defineProps<{
  inv: Item[];
  meta: Metadata;
}>();

const route = useRoute();

const lastUpdatedData = computed(() => {
  const s = (Date.now() - new Date(props.meta.fetched_at).getTime()) / 1000;
  if (s < 90) return "just now";
  if (s < 5400) return Math.round(s / 60) + " min ago";
  if (s < 129600) return Math.round(s / 3600) + "h ago";
  return Math.round(s / 86400) + " days ago";
});
</script>

<template>
  <div
    class="sticky top-0 z-10 flex flex-row items-center gap-4 border-b
      border-gray-700 bg-black px-6 py-4"
  >
    <div class="flex shrink-0 flex-row gap-1">
      <IconLogo class="text-logo w-6" />
      <div class="flex flex-col">
        <span class="font-bold">{{ route.name }}</span>
        <span class="text-muted">Data updated {{ lastUpdatedData }}</span>
      </div>
    </div>
    <ItemProgress :inv="inv" />
  </div>
</template>
