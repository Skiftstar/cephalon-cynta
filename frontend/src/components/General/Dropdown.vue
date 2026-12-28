<script setup lang="ts">
const props = defineProps<{
  options: { label: string; value: string }[];
}>();

const selectedOption = defineModel<string>({ default: "" });
</script>

<template>
  <select
    v-model="selectedOption"
    class="bg-abyss-bg rounded border border-gray-700 p-2"
  >
    <option v-for="option in options" :value="option.value">
      {{ option.label }}
    </option>
  </select>
</template>
