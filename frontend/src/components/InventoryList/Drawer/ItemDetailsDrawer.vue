<script setup lang="ts">
import Drawer from "@/components/General/Drawer.vue";
import type { Item } from "@/types/Inventory";
import ItemDetailsHeader from "./Header/ItemDetailsHeader.vue";

defineProps<{
  item: Item | null;
}>();

const showDrawer = defineModel<boolean>({ default: false });
</script>

<template>
  <Drawer v-model="showDrawer" class="w-[45%]">
    <div v-if="!item" />
    <div v-else>
      <ItemDetailsHeader :item="item" />
    </div>
  </Drawer>
</template>
