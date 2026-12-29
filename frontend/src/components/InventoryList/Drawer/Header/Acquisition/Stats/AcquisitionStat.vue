<script setup lang="ts">
defineProps<{
  label: string;
  value: string;
}>();
</script>

<template>
  <div class="-mr-px -mb-px border border-gray-700 px-3 py-1.5">
    <dt class="text-muted text-xs">{{ label }}</dt>
    <dd class="font-bold tabular-nums">{{ value }}</dd>
  </div>
</template>
