<script setup lang="ts">
import type { InvasionInfo } from "@/util/invasionApi";
import RewardDisplay from "./RewardDisplay.vue";

defineProps<{
  info: InvasionInfo;
}>();
</script>

<template>
  <div class="bg-abyss-bg border-invasion-accent rounded-lg border-b-2 p-2">
    <div class="flex items-center">
      <div class="mr-auto text-right">
        <RewardDisplay
          v-if="info.attacker.reward"
          :reward="info.attacker.reward"
          :color="`bg-${info.attacker.faction}`"
        />
      </div>
      <div class="text-left">
        <RewardDisplay
          v-if="info.defender.reward"
          :reward="info.defender.reward"
          :color="`bg-${info.defender.faction}`"
        />
      </div>
    </div>
    <div class="flex w-full items-center">
      <div
        class="relative h-9 w-full overflow-hidden rounded-b-sm"
        :class="`bg-${info.defender.faction}`"
      >
        <div
          class="h-full transition-[width] duration-300 ease-in-out"
          :class="`bg-${info.attacker.faction}`"
          :style="{ width: `${info.completion}%` }"
        />
        <div
          class="pointer-events-none absolute top-0 left-0 flex h-full w-full
            items-center justify-center text-lg font-bold"
        >
          {{ info.completion.toFixed(2) }}%
        </div>
      </div>
    </div>
    <div class="mt-1 flex justify-center">{{ info.node }}</div>
  </div>
</template>
