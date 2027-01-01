<script setup lang="ts">
import type { Component, Item } from "@/types/Inventory";
import { api } from "@/util/api";
import { computed } from "vue";

const props = defineProps<{
  item: Item;
}>();

const resources = computed(() =>
  props.item.components.filter((c) => c.kind === "resource"),
);

const toggleOwned = async (resource: Component) => {
  const parts = {
    ...props.item.inv.parts,
    [resource.id]: !props.item.inv.parts[resource.id],
  };

  await api<Item>(`/api/inventory/${props.item.name}`, {
    body: JSON.stringify({ parts }),
    method: "PATCH",
  });

  props.item.inv.parts = parts;
};
</script>

<template>
  <template v-if="resources.length">
    <span class="border-b border-gray-700 text-xl font-bold">Resources</span>
    <div class="flex flex-row flex-wrap gap-x-4 gap-y-1">
      <label
        v-for="resource in resources"
        :key="resource.id"
        class="flex flex-row items-center gap-2"
      >
        <input
          type="checkbox"
          class="accent-done size-4"
          :checked="!!item.inv.parts[resource.id]"
          @change="() => toggleOwned(resource)"
        />
        {{ resource.name }}
        <span class="text-muted tabular-nums"
          >×{{ resource.count.toLocaleString() }}</span
        >
      </label>
    </div>
  </template>
</template>
