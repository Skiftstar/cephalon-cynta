<script setup lang="ts">
import type { BuildTags, Item } from "@/types/Inventory";
import { capitalize, computed } from "vue";

const props = defineProps<{
  item: Item;
}>();

const wishlistLabels = ["★", "★ Low", "★ Med", "★ High"];

const label = computed(() => {
  return wishlistLabels[props.item.inv.priority];
});
</script>

<template>
  <span class="text-highlight text-[12px] font-bold">{{ label }}</span>
</template>
