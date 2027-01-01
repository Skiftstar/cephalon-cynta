<script setup lang="ts">
import type { Build, Item } from "@/types/Inventory";
import { computed, ref } from "vue";
import LinkedBuildChip from "./LinkedBuildChip.vue";

const props = defineProps<{
  build: Build;
  inv: Item[];
}>();

const allBuilds = computed(() =>
  props.inv.flatMap((item) =>
    item.inv.builds.map((build) => ({ item, build })),
  ),
);

const buildOptions = computed(() =>
  allBuilds.value
    .filter((b) => b.build.id !== props.build.id)
    .map((b) => ({
      id: b.build.id,
      itemKey: b.item.key,
      label: `${b.item.name} — ${b.build.name}`,
    }))
    .sort((a, b) => a.label.localeCompare(b.label)),
);

// builds that link to this one
const linkedFrom = computed(() =>
  allBuilds.value.filter((b) =>
    b.build.linked?.some((l) => l.build === props.build.id),
  ),
);

const emit = defineEmits<{
  update: [changes: Partial<Build>];
}>();

const search = ref("");

const linkBuild = () => {
  const option = buildOptions.value.find((o) => o.label === search.value);
  if (!option) return;

  search.value = "";

  const linked = props.build.linked ?? [];
  if (linked.some((l) => l.build === option.id)) return;

  emit("update", {
    linked: [...linked, { key: option.itemKey, build: option.id }],
  });
};

const unlinkBuild = (buildId: string) =>
  emit("update", {
    linked: props.build.linked.filter((l) => l.build !== buildId),
  });
</script>

<template>
  <div class="flex flex-col gap-2">
    <span class="text-muted text-[12px] font-bold">Linked builds</span>
    <span v-if="!build.linked?.length" class="text-muted">None yet.</span>
    <div v-else class="flex flex-row flex-wrap gap-2">
      <LinkedBuildChip
        v-for="link in build.linked"
        :key="`${link.key}-${link.build}`"
        :item-key="link.key"
        :build-id="link.build"
        :inv="inv"
        removable
        @remove="() => unlinkBuild(link.build)"
      />
    </div>
    <input
      v-model="search"
      type="text"
      aria-label="Link a build"
      :list="`linked-builds-${build.id}`"
      class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0
        flex-1 items-center gap-2 rounded border border-gray-700 p-2
        outline-none"
      :placeholder="
        buildOptions.length
          ? 'Link a build from another item...'
          : 'No other builds exist yet'
      "
      :disabled="!buildOptions.length"
      @change="linkBuild"
    />
    <datalist :id="`linked-builds-${build.id}`">
      <option
        v-for="option in buildOptions"
        :key="option.id"
        :value="option.label"
      />
    </datalist>

    <template v-if="linkedFrom.length">
      <span class="text-muted text-[12px] font-bold">Linked from</span>
      <div class="flex flex-row flex-wrap gap-2">
        <LinkedBuildChip
          v-for="link in linkedFrom"
          :key="`${link.item.key}-${link.build.id}`"
          :item-key="link.item.key"
          :build-id="link.build.id"
          :inv="inv"
        />
      </div>
    </template>
  </div>
</template>
