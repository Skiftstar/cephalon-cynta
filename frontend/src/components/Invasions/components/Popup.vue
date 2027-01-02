<script setup lang="ts">
import { watch } from "vue";

const props = defineProps<{
  isOpen: boolean;
  title?: string;
}>();

const emit = defineEmits<{
  close: [];
}>();

// Close on Escape key
watch(
  () => props.isOpen,
  (isOpen, _, onCleanup) => {
    if (!isOpen) return;

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") emit("close");
    };

    // Prevent scrolling background
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", handleEscape);

    onCleanup(() => {
      document.body.style.overflow = "unset";
      window.removeEventListener("keydown", handleEscape);
    });
  },
  { immediate: true },
);
</script>

<template>
  <Teleport to="body">
    <div
      v-if="isOpen"
      class="animate-fade-in fixed top-0 left-0 z-1000 flex h-screen w-screen
        items-center justify-center bg-black/60 text-lg leading-[normal]
        backdrop-blur-xs"
      @click="emit('close')"
    >
      <div
        class="bg-abyss-bg animate-slide-up w-9/10 max-w-135 rounded-xl border
          border-gray-700 p-5"
        @click.stop
      >
        <div
          class="border-invasion-accent mb-5 flex items-center justify-between
            border-b pb-2.5"
        >
          <h3 class="my-1 text-xl font-bold">{{ title }}</h3>
          <button
            class="cursor-pointer px-1.5 text-2xl outline-none"
            @click="emit('close')"
          >
            &times;
          </button>
        </div>
        <div>
          <slot />
        </div>
      </div>
    </div>
  </Teleport>
</template>
