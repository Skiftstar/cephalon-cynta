<script setup lang="ts">
import { capitalize, type Ref } from "vue";

const props = defineProps<{
  possibleFilters: string[];
}>();
const activeFilters = defineModel<string[]>("activeFilters", {
  required: true,
});

const toggle = (filter: string) => {
  if (activeFilters.value.includes(filter)) {
    activeFilters.value = activeFilters.value.filter((f) => f !== filter);
  } else {
    activeFilters.value = [...activeFilters.value, filter];
  }
};
</script>

<template>
  <div
    class="flex w-fit divide-x divide-gray-700 rounded border border-gray-700"
  >
    <button
      v-for="filter in possibleFilters"
      :key="filter"
      type="button"
      class="cursor-pointer px-3 py-1"
      :style="{
        borderBottom: `2px solid ${
          activeFilters.includes(filter)
            ? `var(--color-${filter})`
            : 'transparent'
        }`,
        backgroundColor: activeFilters.includes(filter)
          ? `var(--color-abyss-bg-highlight)`
          : 'unset',
      }"
      @click="toggle(filter)"
    >
      <span :style="{ color: `var(--color-${filter})` }">■</span>
      {{ capitalize(filter.replaceAll("_", " ")) }}
    </button>
  </div>
</template>
