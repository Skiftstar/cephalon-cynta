<script setup lang="ts">
import { api } from "@/util/api";
import { onMounted, ref, watch } from "vue";
import InventoryListItem from "./InventoryListItem/InventoryListItem.vue";

const props = defineProps<{
  activeStatusFilters: string[];
  searchQuery: string;
}>();

const inv = ref<any | null>(null);
const error = ref<string | null>(null);
const loading = ref(true);

// watch(
//   userId,
//   async (id, _oldId, onCleanup) => {
//     const controller = new AbortController()
//     onCleanup(() => controller.abort())

//     loading.value = true
//     error.value = null

//     try {
//       inv.value = await api<any>(`/api/inventory`, { signal: controller.signal })
//     } catch (e) {
//       if (controller.signal.aborted) return
//       error.value = e instanceof Error ? e.message : 'Something went wrong'
//     } finally {
//       if (!controller.signal.aborted) loading.value = false
//     }
//   },
//   { immediate: true },
// )

onMounted(async () => {
  try {
    const data = await api<any>("/api/items");

    const items = data.items.map((it: any) => ({
      ...it,
      inv: { ...blankEntry(), ...(data.inventory[it.key] || {}) },
    }));

    inv.value = items;
    console.log(items);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Something went wrong";
  } finally {
    loading.value = false;
  }
});

function blankEntry() {
  return {
    status: "unknown",
    notes: "",
    wishlist: false,
    priority: 0,
    planned: false,
    parts: {},
    builds: [],
  };
}
</script>

<template>
  <p v-if="loading">Loading...</p>
  <p v-else-if="error">Error: {{ error }}</p>

  <div
    v-else
    class="grid grid-cols-[repeat(auto-fill,minmax(160px,1fr))] gap-2 px-4 py-2"
  >
    <InventoryListItem
      v-for="item in inv.filter(
        (i: any) =>
          activeStatusFilters.includes(i.inv.status) &&
          i.name.toLowerCase().includes(searchQuery.toLowerCase()),
      )"
      :key="item.name"
      :item="item"
    />
  </div>
</template>
