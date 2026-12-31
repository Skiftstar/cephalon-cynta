<script setup lang="ts">
import { Status, type Item } from "@/types/Inventory";
import { api } from "@/util/api";
import { capitalize } from "vue";

const props = defineProps<{
  item: Item;
}>();

const changeStatus = async (status: Status) => {
  if (props.item.inv.status === status) return;

  const data = await api<Item>(`/api/inventory/${props.item.name}`, {
    body: JSON.stringify({ status }),
    method: "PATCH",
  });

  props.item.inv.status = status;
};
</script>

<template>
  <div
    class="flex w-fit divide-x divide-gray-700 rounded border border-gray-700"
  >
    <button
      v-for="status in Status"
      :key="status"
      type="button"
      class="cursor-pointer px-4 py-1.5 font-bold"
      :style="{
        backgroundColor: `${
          item.inv.status === status
            ? `var(--color-${status})`
            : 'var(--color-black)'
        }`,
        color: `${item.inv.status === status ? `var(--color-black)` : `unset`}`,
      }"
      @click="() => changeStatus(status)"
    >
      {{ capitalize(status.replaceAll("_", " ")) }}
    </button>
  </div>
</template>
