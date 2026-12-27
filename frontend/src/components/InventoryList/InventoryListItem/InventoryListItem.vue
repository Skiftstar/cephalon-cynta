<script setup lang="ts">
import { BASE_URL } from "@/util/api";
import { computed } from "vue";

const props = defineProps<{
  item: any;
}>();

const imgUrl = computed(() => `${BASE_URL}/img/${props.item.image}`);
const statusClass = computed(() => `text-${props.item.inv.status}`);
</script>

<template>
  <div class="border border-[#1a2345] bg-abyss-bg rounded">
    <div class="border-b border-gray-700 flex justify-center">
      <img :src="imgUrl" :alt="item.name" class="max-w-[84%] p-3" />
    </div>
    <div class="p-1">
      <div class="flex flex-col gap-0.2">
        <span class="font-extrabold">{{ item.name }}</span>
        <span class="text-muted">{{ item.type || item.category }}</span>
      </div>
      <div class="flex items-center gap-1.5" :class="statusClass">
        <span>■</span>
        <span>{{ item.inv.status }}</span>
      </div>
    </div>
  </div>
</template>
