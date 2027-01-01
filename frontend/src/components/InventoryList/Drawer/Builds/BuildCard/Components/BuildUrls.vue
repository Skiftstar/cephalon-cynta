<script setup lang="ts">
import type { Build } from "@/types/Inventory";
import { ref } from "vue";

const props = defineProps<{
  build: Build;
}>();

const emit = defineEmits<{
  update: [changes: Partial<Build>];
}>();

const label = ref("");
const url = ref("");

const addLink = () => {
  const newLink = { label: label.value.trim(), url: url.value.trim() };
  emit("update", { links: [...props.build.links, newLink] });

  label.value = "";
  url.value = "";
};
</script>

<template>
  <div class="flex flex-col gap-2">
    <span class="text-muted text-[12px] font-bold">Links</span>
    <div>
      <a
        v-for="link in build.links"
        :href="link.url"
        target="_blank"
        rel="noopener"
        class="text-highlight self-start text-[14px] underline
          underline-offset-2"
      >
        {{ link.label || link.url }} ↗
      </a>
    </div>
    <form class="flex flex-row gap-2" @submit.prevent="addLink">
      <input
        v-model="label"
        type="text"
        aria-label="Link label"
        class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0
          flex-1 items-center gap-2 rounded border border-gray-700 p-2
          outline-none"
        placeholder="Label..."
      />
      <input
        v-model="url"
        type="url"
        required
        aria-label="Link URL"
        class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0
          flex-1 items-center gap-2 rounded border border-gray-700 p-2
          outline-none"
        placeholder="https://..."
      />

      <button
        class="hover:bg-abyss-bg cursor-pointer border border-gray-700 bg-black
          px-2"
      >
        Add Link
      </button>
    </form>
  </div>
</template>
