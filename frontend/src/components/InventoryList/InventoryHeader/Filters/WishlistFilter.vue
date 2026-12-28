<script setup lang="ts">
import Dropdown from "@/components/General/Dropdown.vue";

const selectedOption = defineModel<string>({ default: "" });
</script>

<template>
  <Dropdown
    v-model="selectedOption"
    :options="[
      { label: `Any Wishlist`, value: `all` },
      { label: `★ on Wishlist`, value: `wishlist` },
      { label: `★ Low and Up`, value: `1` },
      { label: `★ Med and Up`, value: `2` },
      { label: `★ High and Up`, value: `3` },
    ]"
  />
</template>
