<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { BASE_URL } from "@/util/api";
import { capitalize, computed } from "vue";
import NotePill from "./Pills/NotePill.vue";
import BuildTierBadge from "./Pills/BuildTierPill.vue";
import PlannedPill from "./Pills/PlannedPill.vue";
import WishlistPill from "./Pills/WishlistPill.vue";

const props = defineProps<{
  item: Item;
}>();

const imgUrl = computed(() => `${BASE_URL}/img/${props.item.image}`);
const statusClass = computed(() => `text-${props.item.inv.status}`);
const notOwned = computed(
  () =>
    props.item.inv.status === "not_owned" ||
    props.item.inv.status === "unknown",
);
</script>

<template>
  <div
    class="border-outline bg-abyss-bg hover:border-muted cursor-pointer rounded
      border select-none"
    :style="{
      borderBottom: `1px solid var(--color-${item.inv.status})`,
    }"
  >
    <div class="relative flex justify-center border-b border-gray-700">
      <img
        :src="imgUrl"
        :alt="item.name"
        :style="{
          opacity: notOwned ? `.45` : 100,
          filter: notOwned ? `grayscale(1)` : `unset`,
        }"
        class="max-w-[84%] p-3"
        draggable="false"
      />

      <div class="absolute inset-x-2 top-2 flex gap-1">
        <NotePill v-if="item.inv.notes.length" />
        <PlannedPill v-if="item.inv.planned" />
        <BuildTierBadge :item="item" />
        <WishlistPill
          class="ml-auto"
          v-if="item.inv.wishlist && item.inv.status !== 'done'"
          :item="item"
        />
      </div>
    </div>
    <div class="px-2 py-1">
      <div class="gap-0.2 flex flex-col">
        <span
          class="font-extrabold"
          :style="{
            color: notOwned ? `var(--color-muted)` : `unset`,
          }"
          >{{ item.name }}</span
        >
        <span class="text-muted">{{ item.type || item.category }}</span>
      </div>
      <div class="flex items-center gap-1" :class="statusClass">
        <span>■</span>
        <span>{{ capitalize(item.inv.status.replaceAll("_", " ")) }}</span>
      </div>
    </div>
  </div>
</template>
