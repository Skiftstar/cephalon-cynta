<script setup lang="ts">
import type { Drop } from "@/types/Inventory";
import { ref } from "vue";

defineProps<{
  drops: Drop[];
}>();

const LIMIT = 4;
const showAll = ref(false);
</script>

<template>
  <div class="pr-3 pb-2 pl-9 text-sm">
    <div
      v-for="(drop, index) in showAll ? drops : drops.slice(0, LIMIT)"
      :key="index"
      class="flex flex-row items-baseline gap-3 border-t border-gray-700 py-1"
    >
      <span class="flex-1">
        {{ drop.location }}
        <span
          v-if="drop.relicVaulted"
          class="border-vaulted text-vaulted ml-1 rounded-xs border px-1
            text-xs"
          >Vaulted</span
        >
      </span>
      <span
        v-if="drop.chance != null"
        class="tabular-nums"
        :class="
          drop.rarity ? `text-${drop.rarity.toLowerCase()}` : 'text-muted'
        "
        >{{ drop.chance }}%</span
      >
      <span
        class="w-20 text-xs font-bold"
        :class="drop.rarity && `text-${drop.rarity.toLowerCase()}`"
        >{{ drop.rarity }}</span
      >
    </div>
    <button
      v-if="!showAll && drops.length > LIMIT"
      type="button"
      class="text-highlight cursor-pointer text-xs"
      @click="showAll = true"
    >
      Show all {{ drops.length }} locations
    </button>
  </div>
</template>
