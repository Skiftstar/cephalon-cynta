<script setup lang="ts">
import type { Build, Item, ItemInvInfo } from "@/types/Inventory";
import { api } from "@/util/api";
import { onMounted, onUnmounted, ref, useTemplateRef } from "vue";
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

const uploadScreenshots = async (buildId: string, files: File[]) => {
  const item = props.item;

  for (const file of files) {
    const data = await api<{ entry: ItemInvInfo }>(
      `/api/inventory/${item.key}/builds/${buildId}/screenshots`,
      { body: file, method: "POST" },
    );

    item.inv.builds = data.entry.builds;
  }
};

const deleteScreenshot = async (buildId: string, screenshot: string) => {
  const item = props.item;

  const data = await api<{ entry: ItemInvInfo }>(
    `/api/inventory/${item.key}/builds/${buildId}/screenshots/${screenshot}`,
    { method: "DELETE" },
  );

  item.inv.builds = data.entry.builds;
};

// pasted screenshots go to the build that was clicked last
const activeBuildId = ref<string | null>(null);
const buildList = useTemplateRef<HTMLDivElement>("buildList");

const pasteScreenshots = (e: ClipboardEvent) => {
  if (!buildList.value?.checkVisibility()) return;

  const files = [...(e.clipboardData?.files ?? [])].filter((f) =>
    f.type.startsWith("image/"),
  );
  const builds = props.item.inv.builds;
  const build =
    builds.find((b) => b.id === activeBuildId.value) ??
    (builds.length === 1 ? builds[0] : undefined);
  if (!files.length || !build) return;

  e.preventDefault();
  uploadScreenshots(build.id, files);
};

onMounted(() => document.addEventListener("paste", pasteScreenshots));
onUnmounted(() => document.removeEventListener("paste", pasteScreenshots));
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
  <div v-else ref="buildList" class="flex flex-col gap-2">
    <BuildCard
      v-for="build in item.inv.builds"
      :key="build.id"
      :build="build"
      :inv="inv"
      @update="(changes) => updateBuild(build.id, changes)"
      @delete="() => deleteBuild(build.id)"
      @upload-screenshots="(files) => uploadScreenshots(build.id, files)"
      @delete-screenshot="
        (screenshot) => deleteScreenshot(build.id, screenshot)
      "
      @pointerdown="activeBuildId = build.id"
    />
  </div>
</template>
