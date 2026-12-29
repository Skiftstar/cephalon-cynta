<script setup lang="ts">
import type { Item } from "@/types/Inventory";
import { BASE_URL } from "@/util/api";
import { computed } from "vue";
import CategoryPill from "../Pills/CategoryPill.vue";

const props = defineProps<{
  item: Item;
}>();

const imgUrl = computed(() => `${BASE_URL}/img/${props.item.image}`);
</script>

<template>
  <div class="flex flex-col gap-4">
    <div class="flex flex-row items-center gap-4">
      <img
        :src="imgUrl"
        :alt="item.name"
        class="bg-abyss-bg max-w-[15%] rounded border border-gray-700 p-3"
        draggable="false"
      />
      <div class="flex flex-col gap-2">
        <span class="text-2xl font-bold">{{ item.name }}</span>
        <div class="flex flex-row gap-2">
          <CategoryPill v-if="item.category" :label="item.category" />
          <CategoryPill
            v-if="item.type && item.type !== item.category"
            :label="item.type"
          />
        </div>
        <a
          v-if="item.wiki"
          :href="item.wiki"
          target="_blank"
          rel="noopener"
          class="text-highlight self-start underline underline-offset-2"
        >
          Open wiki ↗
        </a>
      </div>
    </div>
    <span class="text-muted w-[75%]">{{ item.description }}</span>
  </div>
</template>
