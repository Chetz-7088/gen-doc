<script setup lang="ts">
withDefaults(
  defineProps<{
    title: string;
    subtitle?: string;
    icon?: string;
  }>(),
  {
    subtitle: "",
    icon: "M13 10V3L4 14h7v7l9-11h-7z",
  }
);
</script>

<template>
  <div class="flex flex-col items-center justify-center px-6 py-20 text-center">
    <span
      class="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-indigo-400/20 bg-indigo-500/10 text-indigo-300"
    >
      <svg
        class="h-7 w-7"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path :d="icon"></path>
      </svg>
    </span>

    <h3 class="text-lg font-semibold text-white">{{ title }}</h3>

    <p v-if="subtitle" class="mt-1.5 max-w-md text-sm text-slate-400">
      {{ subtitle }}
    </p>

    <div v-if="$slots.action" class="mt-6">
      <slot name="action" />
    </div>
  </div>
</template>