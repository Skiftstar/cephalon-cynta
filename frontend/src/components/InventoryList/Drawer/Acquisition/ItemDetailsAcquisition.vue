<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { formatDuration } from "@/util/formatUtil";
import { computed } from "vue";
import AcquisitionStat from "./Stats/AcquisitionStat.vue";

const props = defineProps<{
  item: Item;
}>();

const shouldShow = computed(
  () =>
    props.item.marketCost != null ||
    props.item.bpCost != null ||
    props.item.buildPrice != null ||
    !!props.item.buildTime ||
    props.item.released != null ||
    props.item.tradable != null,
);
</script>

<template>
  <div v-if="shouldShow" class="flex flex-col gap-4">
    <span class="border-b border-gray-700 text-xl font-bold">Acquisition</span>
    <div
      class="grid grid-cols-[repeat(auto-fill,minmax(160px,1fr))] pr-px pb-px"
    >
      <AcquisitionStat
        v-if="item.marketCost != null"
        label="Market"
        :value="`${item.marketCost.toLocaleString()} plat`"
      />
      <AcquisitionStat
        v-if="item.bpCost != null"
        label="Blueprint (market)"
        :value="`${item.bpCost.toLocaleString()} cr`"
      />
      <AcquisitionStat
        v-if="item.buildPrice != null"
        label="Build cost"
        :value="`${item.buildPrice.toLocaleString()} cr`"
      />
      <AcquisitionStat
        v-if="item.buildTime"
        label="Build time"
        :value="formatDuration(item.buildTime)"
      />
      <AcquisitionStat
        v-if="item.released != null"
        label="Released"
        :value="item.released"
      />
      <AcquisitionStat
        v-if="item.tradable != null"
        label="Tradable"
        :value="item.tradable ? 'Yes' : 'No'"
      />
    </div>
  </div>
</template>
