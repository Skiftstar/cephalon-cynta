<script setup lang="ts">
import type { Component, Item } from "@/types/Inventory";
import { getOwnedCount } from "@/util/itemUtil";
import { computed } from "vue";
import CategoryPill from "../../Pills/CategoryPill.vue";
import DropList from "../DropList/DropList.vue";

const props = defineProps<{
  item: Item;
  component: Component;
}>();

const owned = computed(() => getOwnedCount(props.item, props.component));
</script>

<template>
  <div
    class="bg-abyss-bg rounded border border-gray-700"
    :style="{
      borderLeft:
        owned >= component.count
          ? `3px solid var(--color-done)`
          : owned
            ? `3px solid var(--color-unfinished)`
            : undefined,
    }"
  >
    <div class="flex flex-row items-center gap-3 px-3 py-2">
      <div class="flex flex-row gap-1">
        <input
          v-for="copy in component.count"
          :key="copy"
          type="checkbox"
          class="accent-done size-4"
          :checked="copy <= owned"
          :aria-label="`${component.name} ${copy} of ${component.count}`"
          @click.prevent
        />
      </div>
      <span
        class="font-bold"
        :class="{ 'text-muted': owned >= component.count }"
        >{{ component.name }}</span
      >
      <span v-if="component.count > 1" class="text-muted tabular-nums"
        >{{ owned }}/{{ component.count }}</span
      >
      <div class="ml-auto flex flex-row items-center gap-2">
        <CategoryPill
          v-if="component.ducats"
          :label="`${component.ducats} ducats`"
        />
        <CategoryPill
          v-if="
            component.name === 'Blueprint' &&
            component.kind === 'part' &&
            !component.drops.length &&
            item.bpCost
          "
          label="Market"
        />
      </div>
    </div>
    <DropList v-if="component.drops.length" :drops="component.drops" />
  </div>
</template>
