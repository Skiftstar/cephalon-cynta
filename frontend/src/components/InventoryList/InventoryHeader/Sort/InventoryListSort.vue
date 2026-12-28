<script setup lang="ts">
import Dropdown from "@/components/General/Dropdown.vue";

const selectedOption = defineModel<string>({ default: "" });
</script>

<template>
  <Dropdown
    v-model="selectedOption"
    :options="[
      { label: `Sort: Name`, value: `name` },
      { label: `Sort: Wishlist/Priority`, value: `wishlist` },
      { label: `Sort: Status`, value: `status` },
    ]"
  />
</template>
