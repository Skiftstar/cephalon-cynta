<script setup lang="ts">
import { computed, ref } from "vue";

const props = defineProps<{
  timerMinutes: number;
  timerSeconds: number;
  isRefreshing: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
}>();

const isHovered = ref(false);

const timerDisplay = computed(
  () => `${props.timerMinutes}:${String(props.timerSeconds).padStart(2, "0")}`,
);

const handleClick = () => {
  if (!props.isRefreshing) {
    emit("refresh");
    isHovered.value = false;
  }
};
</script>

<template>
  <button
    class="w-35 cursor-pointer rounded-lg px-2 py-1 text-center text-lg
      font-normal outline-none"
    :class="
      isRefreshing ? 'bg-Grineer' : isHovered ? 'bg-Infested' : 'bg-Corpus'
    "
    @click="handleClick"
    @mouseenter="isHovered = true"
    @mouseleave="isHovered = false"
  >
    {{
      isRefreshing
        ? "Loading..."
        : isHovered
          ? "Refresh?"
          : `Refresh: ${timerDisplay}`
    }}
  </button>
</template>
