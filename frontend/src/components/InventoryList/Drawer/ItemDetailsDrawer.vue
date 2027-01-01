<script setup lang="ts">
import Drawer from "@/components/General/Drawer.vue";
import type { Item } from "@/types/Inventory";
import ItemDetailsHeader from "./GeneralInfo/ItemDetailsHeader.vue";
import ItemDetailsStatus from "./Status/ItemDetailsStatus.vue";
import ItemDetailsAcquisition from "./Acquisition/ItemDetailsAcquisition.vue";
import ItemDetailsComponents from "./Components/ItemDetailsComponents.vue";
import ItemDetailsResources from "./Resources/ItemDetailsResources.vue";
import ItemDetailsNotes from "./Notes/ItemDetailsNotes.vue";
import ItemDetailsBuilds from "./Builds/ItemDetailsBuilds.vue";

defineProps<{
  item: Item | null;
  inv: Item[];
}>();

const showDrawer = defineModel<boolean>({ default: false });
</script>

<template>
  <Drawer v-model="showDrawer" class="w-[50%] scrollbar-thumb-gray-700">
    <div v-if="!item" />
    <div v-else class="flex flex-col gap-4">
      <ItemDetailsHeader :item="item" />
      <ItemDetailsStatus :item="item" />
      <!-- Honestly this whole order stuff is really confusing to read, but kinda hard to make it readable imho
      Basically, if the item is NOT done, the order is:
      Header -> Status -> Acquisition -> Comp -> Resources -> Notes -> Builds

      If the item IS done, the order is:
      Header -> Status -> Builds -> Notes -> Acquisition -> Comp -> Resources -->
      <div
        class="flex flex-col gap-4"
        :class="{ 'order-last': item.inv.status === 'done' }"
      >
        <ItemDetailsAcquisition :item="item" />
        <ItemDetailsComponents :item="item" />
        <ItemDetailsResources :item="item" />
      </div>
      <div
        class="flex flex-col gap-4"
        :class="{ 'order-last': item.inv.status !== 'done' }"
      >
        <ItemDetailsBuilds :item="item" :inv="inv" />
      </div>
      <ItemDetailsNotes :key="item.key" :item="item" />
    </div>
  </Drawer>
</template>
