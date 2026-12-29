<script setup lang="ts">
import Drawer from "@/components/General/Drawer.vue";
import type { Item } from "@/types/Inventory";
import ItemDetailsHeader from "./Header/GeneralInfo/ItemDetailsHeader.vue";
import ItemDetailsStatus from "./Header/Status/ItemDetailsStatus.vue";
import ItemDetailsAcquisition from "./Header/Acquisition/ItemDetailsAcquisition.vue";

defineProps<{
  item: Item | null;
}>();

const showDrawer = defineModel<boolean>({ default: false });
</script>

<template>
  <Drawer v-model="showDrawer" class="w-[45%]">
    <div v-if="!item" />
    <div v-else class="flex flex-col gap-4">
      <ItemDetailsHeader :item="item" />
      <ItemDetailsStatus :item="item" />
      <ItemDetailsAcquisition v-if="item.inv.status !== 'done'" :item="item" />
    </div>
  </Drawer>
</template>
