<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";
import { api } from "@/util/api";
import BuildCard from "./BuildCard/BuildCard.vue";

const props = defineProps<{
  item: Item;
  inv: Item[];
}>();

const saveBuilds = async (builds: Build[]) => {
  const item = props.item;

  await api<Item>(`/api/inventory/${item.name}`, {
    body: JSON.stringify({ builds }),
    method: "PATCH",
  });

  item.inv.builds = builds;
};

const addBuild = () => {
  const builds = props.item.inv.builds;
  const newBuild: Build = {
    id: crypto.randomUUID().slice(0, 8),
    name: `Build ${builds.length + 1}`,
    notes: "",
    tags: { sp: false, icebind: false, levelcap: false },
    links: [],
    screenshots: [],
    linked: [],
  };

  return saveBuilds([...builds, newBuild]);
};

const updateBuild = (buildId: string, changes: Partial<Build>) =>
  saveBuilds(
    props.item.inv.builds.map((b) =>
      b.id === buildId ? { ...b, ...changes } : b,
    ),
  );

const deleteBuild = (buildId: string) =>
  saveBuilds(props.item.inv.builds.filter((b) => b.id !== buildId));
</script>

<template>
  <div class="flex flex-row items-center border-b border-gray-700 pb-1">
    <span class="text-xl font-bold">Builds</span>
    <button
      type="button"
      class="hover:bg-abyss-bg ml-auto cursor-pointer border border-gray-700
        bg-black px-2 py-1 font-bold"
      @click="addBuild"
    >
      + New build
    </button>
  </div>

  <div v-if="item.inv.builds.length === 0">
    <span class="text-muted">No builds yet</span>
  </div>
  <div v-else class="flex flex-col gap-2">
    <BuildCard
      v-for="build in item.inv.builds"
      :key="build.id"
      :build="build"
      :inv="inv"
      @update="(changes) => updateBuild(build.id, changes)"
      @delete="() => deleteBuild(build.id)"
    />
  </div>
</template>
