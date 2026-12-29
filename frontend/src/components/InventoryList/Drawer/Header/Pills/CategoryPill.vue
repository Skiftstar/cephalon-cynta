<script setup lang="ts">
defineProps<{
  label: string;
}>();
</script>

<template>
  <span
    class="bg-abyss-bg text-muted rounded-xs border border-gray-700 px-2
      font-bold"
    >{{ label }}</span
  >
</template>
