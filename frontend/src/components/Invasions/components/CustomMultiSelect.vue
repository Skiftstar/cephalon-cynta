<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, useTemplateRef } from "vue";

const props = withDefaults(
  defineProps<{
    options: string[];
    selectedItems: string[];
    placeholder?: string;
  }>(),
  { placeholder: "Search..." },
);

const emit = defineEmits<{
  change: [values: string[]];
}>();

const isOpen = ref(false);
const inputValue = ref("");
const containerRef = useTemplateRef<HTMLDivElement>("containerRef");

const filteredOptions = computed(() =>
  props.options
    .filter((opt) => opt.toLowerCase().includes(inputValue.value.toLowerCase()))
    .sort(),
);

const handleClickOutside = (event: MouseEvent) => {
  if (
    containerRef.value &&
    !containerRef.value.contains(event.target as Node)
  ) {
    isOpen.value = false;
  }
};
onMounted(() => document.addEventListener("mousedown", handleClickOutside));
onUnmounted(() =>
  document.removeEventListener("mousedown", handleClickOutside),
);

const handleSelect = (option: string) => {
  // Prevent duplicates
  if (!props.selectedItems.includes(option)) {
    emit("change", [...props.selectedItems, option]);
  }
  inputValue.value = "";
  isOpen.value = false;
};

const removeItem = (itemToRemove: string) => {
  emit(
    "change",
    props.selectedItems.filter((item) => item !== itemToRemove),
  );
};
</script>

<template>
  <div class="relative mb-5 w-full">
    <div
      class="flex flex-wrap items-center justify-start gap-2 py-2 transition-all
        duration-500"
    >
      <div
        v-for="item in selectedItems"
        :key="item"
        @click="removeItem(item)"
        class="bg-Infested hover:bg-Grineer flex h-9.5 cursor-pointer
          items-center rounded px-2 py-1 whitespace-nowrap"
      >
        <span>{{ item }}</span>
      </div>
    </div>

    <div ref="containerRef">
      <div
        class="flex min-h-12 w-full cursor-text flex-wrap gap-2 border
          border-gray-700"
      >
        <input
          v-model="inputValue"
          class="w-full border border-gray-700 bg-black py-3 pl-3 text-sm
            transition-all duration-300 outline-none"
          :placeholder="placeholder"
          @input="isOpen = true"
          @focus="isOpen = true"
        />
      </div>

      <ul
        v-if="isOpen"
        class="bg-abyss-bg absolute top-full right-0 left-0 z-9999 max-h-62.5
          overflow-y-auto border border-t-0 border-gray-700"
      >
        <li
          v-for="option in filteredOptions.filter(
            (option) => !selectedItems.includes(option),
          )"
          :key="option"
          class="bg-abyss-bg cursor-pointer px-4 py-3 text-base
            transition-colors duration-200 hover:bg-gray-700"
          @click="handleSelect(option)"
        >
          {{ option }}
        </li>
      </ul>
    </div>
  </div>
</template>
