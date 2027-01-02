<script setup lang="ts">
import CustomMultiSelect from "./CustomMultiSelect.vue";
import { getInvasionDrops } from "@/util/invasionUtil";
import { onMounted } from "vue";

defineProps<{
  selectedFilters: string[];
}>();

const emit = defineEmits<{
  selectionChange: [values: string[]];
}>();

const requestPermission = () => {
  if (!("Notification" in window)) {
    console.log("This browser does not support desktop notification");
    return;
  }

  Notification.requestPermission().then((permission) => {
    if (permission === "granted") {
      console.log("Permission granted!");
    }
  });
};

onMounted(requestPermission);
</script>

<template>
  <div>
    <CustomMultiSelect
      :options="getInvasionDrops()"
      placeholder="Filter by Reward..."
      :selected-items="selectedFilters"
      @change="(values) => emit('selectionChange', values)"
    />
  </div>
</template>
