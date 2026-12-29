<script setup lang="ts">
import { Status, type Item } from "@/types/Inventory";
import { capitalize } from "vue";
import ItemStatus from "./Actions/ItemStatus.vue";
import ItemWishlist from "./Actions/ItemWishlist.vue";

defineProps<{
  item: Item;
}>();
</script>

<template>
  <span class="border-b border-gray-700 text-xl font-bold"> Status </span>
  <div class="flex flex-row">
    <ItemStatus :item="item" />
    <ItemWishlist
      v-if="item.inv.status !== 'done'"
      class="ml-auto"
      :item="item"
    />
  </div>
</template>
