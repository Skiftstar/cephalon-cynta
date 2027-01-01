<script setup lang="ts">
import type { Build } from "@/types/Inventory";
import { ref } from "vue";

const props = defineProps<{
  build: Build;
}>();

const emit = defineEmits<{
  update: [changes: Partial<Build>];
}>();

const draft = ref(props.build.notes);

const changeNotes = () => {
  if (draft.value === props.build.notes) return;

  emit("update", { notes: draft.value });
};
</script>

<template>
  <textarea
    class="bg-abyss-bg focus-within:border-highlight h-38 rounded border
      border-gray-700 p-2 outline-none"
    placeholder="Notes..."
    v-model="draft"
    @focusout="changeNotes"
  />
</template>
