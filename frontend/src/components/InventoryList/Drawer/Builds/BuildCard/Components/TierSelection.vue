<script setup lang="ts">
import type { Build, BuildTags } from "@/types/Inventory";
import { computed } from "vue";

const props = defineProps<{
  build: Build;
}>();

const tiers = [
  // using an em dash just because it's wider feels
  // diabolical in this day and age
  { label: "—", value: "none" },
  { label: "Steel Path", value: "sp" },
  { label: "Icebind", value: "icebind" },
  { label: "Levelcap", value: "levelcap" },
];

const highestTier = computed(
  () =>
    tiers.filter((t) => props.build.tags[t.value as keyof BuildTags]).at(-1)
      ?.value ?? "none",
);

const emit = defineEmits<{
  update: [changes: Partial<Build>];
}>();

// tiers build on each other, so a tier also includes all the lower ones
const changeTier = (newTier: string) => {
  if (newTier === highestTier.value) return;

  emit("update", {
    tags: {
      sp: newTier !== "none",
      icebind: newTier === "icebind" || newTier === "levelcap",
      levelcap: newTier === "levelcap",
    },
  });
};
</script>

<template>
  <div class="flex flex-row items-center gap-2">
    <div class="divide-x divide-gray-700 border border-gray-700">
      <button
        v-for="tier in tiers"
        :key="tier.label"
        type="button"
        class="text-muted cursor-pointer bg-black px-4 py-1.5 font-bold"
        :style="{
          borderBottom: `${build.tags[tier.value as keyof BuildTags] === true ? `1px solid var(--color-${tier.value})` : `unset`}`,
          backgroundColor: `${highestTier === tier.value ? `var(--color-${tier.value})` : `${build.tags[tier.value as keyof BuildTags] === true ? `var(--color-abyss-bg)` : `var(--color-black)`}`}`,
          color: `${highestTier === tier.value && highestTier !== 'none' ? `var(--color-black)` : `${build.tags[tier.value as keyof BuildTags] === true ? `var(--color-${tier.value})` : `unset`}`}`,
        }"
        @click="() => changeTier(tier.value)"
      >
        {{ tier.label }}
      </button>
    </div>
  </div>
</template>
