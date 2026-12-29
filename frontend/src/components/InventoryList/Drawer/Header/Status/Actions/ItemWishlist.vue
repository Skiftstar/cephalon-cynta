<script setup lang="ts">
import { Status, type Item } from "@/types/Inventory";
import { capitalize } from "vue";

defineProps<{
  item: Item;
}>();

const wishlistStatus = [
  { label: "Not wanted", value: "none" },
  { label: "★", value: 0 },
  { label: "Low", value: 1 },
  {
    label: "Med",
    value: 2,
  },
  {
    label: "High",
    value: 3,
  },
];
</script>

<template>
  <div
    class="flex w-fit divide-x divide-gray-700 rounded border border-gray-700"
  >
    <button
      v-for="status in wishlistStatus"
      :key="status.label"
      type="button"
      class="cursor-pointer px-4 py-1.5 font-bold"
      :style="{
        backgroundColor: `${
          status.value === 'none' && item.inv.wishlist === false
            ? `var(--color-gray-700)`
            : item.inv.wishlist === true && item.inv.priority === status.value
              ? `var(--color-highlight)`
              : `var(--color-black)`
        }`,
        color: `${
          status.value === 'none' && item.inv.wishlist === false
            ? `unset`
            : item.inv.wishlist === true && item.inv.priority === status.value
              ? `var(--color-black)`
              : `unset`
        }`,
      }"
    >
      {{ capitalize(status.label.replaceAll("_", " ")) }}
    </button>
  </div>
</template>
