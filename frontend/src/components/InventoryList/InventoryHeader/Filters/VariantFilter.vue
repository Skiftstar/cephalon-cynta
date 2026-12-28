<script setup lang="ts">
import Dropdown from "@/components/General/Dropdown.vue";

const selectedOption = defineModel<string>({ default: "" });
</script>

<template>
  <Dropdown
    v-model="selectedOption"
    :options="[
      { label: `All variants`, value: `all` },
      { label: `Prime`, value: `prime` },
      { label: `Kuva`, value: `kuva` },
      { label: `Tenet`, value: `tenet` },
      { label: `Coda`, value: `coda` },
      { label: `Standard (none of these)`, value: `normal` },
    ]"
  />
</template>
