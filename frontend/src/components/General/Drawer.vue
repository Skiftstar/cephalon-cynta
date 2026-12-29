<script setup lang="ts">
import { useTemplateRef, watchEffect } from "vue";

const open = defineModel<boolean>({ required: true });
const dialog = useTemplateRef<HTMLDialogElement>("dialog");

watchEffect(
  () => {
    if (open.value) dialog.value?.showModal();
    else dialog.value?.close();
  },
  { flush: "post" },
);
</script>

<template>
  <dialog
    ref="dialog"
    class="text-text border-outline ml-auto h-dvh max-h-none w-96
      translate-x-full border-l bg-black outline-none transition-all
      transition-discrete duration-300 backdrop:bg-black/50 open:translate-x-0
      starting:open:translate-x-full"
    @close="open = false"
    @click.self="open = false"
  >
    <div class="h-full overflow-y-auto p-4">
      <slot />
    </div>
  </dialog>
</template>
