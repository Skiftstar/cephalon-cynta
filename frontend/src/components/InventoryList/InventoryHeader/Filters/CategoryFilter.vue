<script setup lang="ts">
import Dropdown from "@/components/General/Dropdown.vue";

const selectedOption = defineModel<string>({ default: "" });
</script>

<template>
  <Dropdown
    v-model="selectedOption"
    :options="[
      { label: `All categories`, value: `all` },
      { label: `Arch-Gun`, value: `Arch-Gun` },
      { label: `Arch-Melee`, value: `Arch-Melee` },
      { label: `Archwing`, value: `Archwing` },
      { label: `Melee`, value: `Melee` },
      { label: `Misc`, value: `Misc` },
      { label: `Unlisted`, value: `Unlisted` },
      { label: `Pets`, value: `Pets` },
      { label: `Primary`, value: `Primary` },
      { label: `Secondary`, value: `Secondary` },
      { label: `Sentinels`, value: `Sentinels` },
      { label: `Warframes`, value: `Warframes` },
    ]"
  />
</template>
