<script setup lang="ts">
import type { Build } from "@/types/Inventory";
import { BASE_URL } from "@/util/api";
import { useTemplateRef } from "vue";

defineProps<{
  build: Build;
}>();

const emit = defineEmits<{
  upload: [files: File[]];
  delete: [screenshot: string];
}>();

const fileInput = useTemplateRef<HTMLInputElement>("fileInput");

const uploadSelected = () => {
  const input = fileInput.value;
  if (!input?.files?.length) return;

  emit("upload", [...input.files]);
  // otherwise selecting the same file again wouldn't trigger a change
  input.value = "";
};

const deleteScreenshot = (screenshot: string) => {
  if (!confirm("Delete this screenshot?")) return;

  emit("delete", screenshot);
};
</script>

<template>
  <div class="flex flex-col gap-2">
    <div>
      <div
        v-for="screenshot in build.screenshots"
        :key="screenshot"
        class="group relative w-fit p-3"
      >
        <img
          :src="`${BASE_URL}/uploads/${screenshot}`"
          alt="Screenshot of Build"
          class="max-h-100"
          draggable="false"
        />
        <button
          type="button"
          class="hover:bg-abyss-bg absolute top-5 right-5 cursor-pointer border
            border-gray-700 bg-black px-2 py-1 opacity-0 group-hover:opacity-100
            hover:text-red-500 focus-visible:opacity-100"
          @click="() => deleteScreenshot(screenshot)"
        >
          Delete
        </button>
      </div>
    </div>
    <input
      ref="fileInput"
      type="file"
      accept="image/png,image/jpeg,image/webp,image/gif"
      multiple
      class="hidden"
      @change="uploadSelected"
    />
    <button
      type="button"
      class="text-muted hover:border-muted cursor-pointer rounded border
        border-dashed border-gray-700 p-2 text-[12px]"
      @click="fileInput?.click()"
    >
      Add screenshot (Click or Paste)
    </button>
  </div>
</template>
