<script setup lang="ts">
import Dropdown from "@/components/General/Dropdown.vue";

const selectedOption = defineModel<string>({ default: "" });
</script>

<template>
  <Dropdown
    v-model="selectedOption"
    :options="[
      { label: `Any Build`, value: `all` },
      { label: `Steel Path+`, value: `sp` },
      { label: `Icebind+`, value: `icebind` },
      { label: `Levelcap`, value: `levelcap` },
      { label: `Planned`, value: `planned` },
    ]"
  />
</template>
