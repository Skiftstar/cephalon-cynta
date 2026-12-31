<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { api } from "@/util/api";
import { ref } from "vue";

const props = defineProps<{
  item: Item;
}>();

const draft = ref(props.item.inv.notes);

const changeNotes = async (notes: string) => {
  if (notes === props.item.inv.notes) return;

  const data = await api<Item>(`/api/inventory/${props.item.name}`, {
    body: JSON.stringify({ notes }),
    method: "PATCH",
  });

  props.item.inv.notes = notes;
};
</script>

<template>
  <span class="border-b border-gray-700 text-xl font-bold">Notes</span>

  <textarea
    class="bg-abyss-bg focus-within:border-highlight h-38 rounded border
      border-gray-700 p-2 outline-none"
    placeholder="Notes..."
    v-model="draft"
    @focusout="() => changeNotes(draft)"
  />
</template>
