<script setup lang="ts">
import { Status, type Item } from "@/types/Inventory";
import { api } from "@/util/api";
import { capitalize } from "vue";

const props = defineProps<{
  item: Item;
}>();

const wishlistStatus: {
  label: string;
  value: "none" | number;
}[] = [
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

const changeWishlistStatus = async (value: "none" | number) => {
  const onWishlist = value !== "none";
  const priority = value === "none" ? 0 : value;

  if (
    props.item.inv.wishlist === onWishlist &&
    props.item.inv.priority === priority
  )
    return;

  const data = await api<Item>(`/api/inventory/${props.item.name}`, {
    body: JSON.stringify({ wishlist: onWishlist, priority }),
    method: "PATCH",
  });

  props.item.inv.wishlist = onWishlist;
  props.item.inv.priority = priority;
};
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
      @click="() => changeWishlistStatus(status.value)"
    >
      {{ capitalize(status.label.replaceAll("_", " ")) }}
    </button>
  </div>
</template>
