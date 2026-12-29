<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { formatDuration } from "@/util/formatUtil";
import AcquisitionStat from "./Stats/AcquisitionStat.vue";

defineProps<{
  item: Item;
}>();
</script>

<template>
  <!-- Only shown if at least one stat (dd) is rendered -->
  <div class="hidden flex-col gap-4 has-[dd]:flex">
    <span class="border-b border-gray-700 text-xl font-bold">Acquisition</span>
    <dl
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
    </dl>
  </div>
</template>
