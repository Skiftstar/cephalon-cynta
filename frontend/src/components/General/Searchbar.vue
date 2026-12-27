<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";

const searchQuery = defineModel<string>("searchQuery", { default: "" });

const inputEl = ref<HTMLInputElement | null>(null);

const isTyping = () => {
  const el = document.activeElement;
  return (
    el instanceof HTMLElement &&
    (el.isContentEditable || el.matches("input, textarea, select"))
  );
};

const onKeydown = (e: KeyboardEvent) => {
  const slash = e.key === "/" && !e.ctrlKey && !e.metaKey && !e.altKey;
  const ctrlK =
    (e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k";

  if (ctrlK || (slash && !isTyping())) {
    e.preventDefault();
    inputEl.value?.focus();
    inputEl.value?.select();
  }
};

onMounted(() => window.addEventListener("keydown", onKeydown, true));
onUnmounted(() => window.removeEventListener("keydown", onKeydown, true));
</script>

<template>
  <label
    class="border-outline focus-within:border-selected-border bg-abyss-bg flex
      w-full items-center gap-2 rounded border p-2"
  >
    <svg
      class="text-muted size-4 shrink-0 translate-y-px"
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <circle
        cx="11"
        cy="11"
        r="7"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
      />
      <path
        d="m20 20-4-4"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
      />
    </svg>

    <input
      ref="inputEl"
      type="text"
      aria-label="Search items"
      class="min-w-0 flex-1 outline-none"
      placeholder="Search Items... ( / or Ctrl + K )"
      v-model="searchQuery"
    />
  </label>
</template>
