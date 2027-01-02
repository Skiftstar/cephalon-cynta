<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterView } from "vue-router";
import { useInvasionPolling } from "./composables/useInvasions";
import { api } from "./util/api";
import Header from "./components/Header/Header.vue";
import type { Item } from "./types/Inventory";
import type { Metadata } from "./types/Meta";

const inv = ref<Item[] | null>(null);
const meta = ref<Metadata | null>(null);
const error = ref<string | null>(null);
const loading = ref(true);

useInvasionPolling();

onMounted(async () => {
  try {
    const data = await api<any>("/api/items");

    meta.value = data.meta;

    const items = data.items.map((it: any) => ({
      ...it,
      inv: { ...blankEntry(), ...(data.inventory[it.key] || {}) },
    }));

    inv.value = items;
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

  <div v-else>
    <Header :inv="inv!" :meta="meta!" />
    <RouterView class="bg-black" :inv="inv!" />
  </div>
</template>
