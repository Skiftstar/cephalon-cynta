<script setup lang="ts">
import type { Build } from "@/types/Inventory";
import { ref } from "vue";

const props = defineProps<{
  build: Build;
}>();

const emit = defineEmits<{
  update: [changes: Partial<Build>];
}>();

const draft = ref(props.build.name);

const changeName = () => {
  draft.value = draft.value.trim() || "Build";
  if (draft.value === props.build.name) return;

  emit("update", { name: draft.value });
};
</script>

<template>
  <input
    type="text"
    aria-label="Build name"
    class="focus-within:border-highlight bg-abyss-bg flex w-full min-w-0 flex-1
      items-center gap-2 rounded border border-gray-700 p-2 outline-none"
    placeholder="Build Name..."
    v-model="draft"
    @focusout="changeName"
  />
</template>
