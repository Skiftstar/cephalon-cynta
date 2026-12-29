<script setup lang="ts">
import Drawer from "@/components/General/Drawer.vue";
import type { Item } from "@/types/Inventory";
import ItemDetailsHeader from "./GeneralInfo/ItemDetailsHeader.vue";
import ItemDetailsStatus from "./Status/ItemDetailsStatus.vue";
import ItemDetailsAcquisition from "./Acquisition/ItemDetailsAcquisition.vue";
import ItemDetailsComponents from "./Components/ItemDetailsComponents.vue";
import ItemDetailsResources from "./Resources/ItemDetailsResources.vue";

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
      <ItemDetailsAcquisition :item="item" />
      <ItemDetailsComponents :item="item" />
      <ItemDetailsResources :item="item" />
    </div>
  </Drawer>
</template>
