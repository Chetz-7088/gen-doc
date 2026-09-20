<script setup lang="ts">
withDefaults(
  defineProps<{
    size?: "sm" | "md" | "lg";
    label?: string;
  }>(),
  { size: "md", label: "Loading..." }
);
</script>

<template>
  <div class="flex flex-col items-center justify-center gap-4 py-16 text-center">
    <div
      class="relative flex items-center justify-center"
      :class="{
        'h-9 w-9': size === 'sm',
        'h-12 w-12': size === 'md',
        'h-16 w-16': size === 'lg',
      }"
    >
      <div class="absolute inset-0 rounded-full bg-indigo-500/20 blur-xl"></div>
      <svg class="relative h-full w-full animate-spin text-indigo-400" viewBox="0 0 24 24" fill="none">
        <circle class="opacity-15" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" />
        <path class="text-indigo-300" d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round" />
      </svg>
    </div>
    <p v-if="label" class="text-sm text-slate-400">{{ label }}</p>
  </div>
</template>