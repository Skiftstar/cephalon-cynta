<script setup lang="ts">
import { useRoute } from "vue-router";
import IconLogo from "../icons/IconLogo.vue";
import type { Metadata } from "@/types/Meta";
import type { Item } from "@/types/Inventory";
import { formatTimeAgo } from "@/util/formatUtil";
import ItemProgress from "./ItemProgress/ItemProgress.vue";

defineProps<{
  inv: Item[];
  meta: Metadata;
}>();

const route = useRoute();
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
        <span class="text-muted"
          >Data updated {{ formatTimeAgo(meta.fetched_at) }}</span
        >
      </div>
    </div>
    <ItemProgress :inv="inv" />
  </div>
</template>
