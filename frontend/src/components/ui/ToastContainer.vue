<script setup lang="ts">
import { useToastStore } from "../../stores/toast";

const toastStore = useToastStore();

const ICONS: Record<string, string> = {
  success: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
  error: "M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m8-2a9 9 0 11-18 0 9 9 0 0118 0z",
  info: "M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
};

const ACCENTS: Record<string, string> = {
  success: "border-emerald-400/30 bg-emerald-500/10 text-emerald-300",
  error: "border-rose-400/30 bg-rose-500/10 text-rose-300",
  info: "border-sky-400/30 bg-sky-500/10 text-sky-300",
};
</script>

<template>
  <div class="pointer-events-none fixed right-4 bottom-4 z-50 flex w-full max-w-sm flex-col gap-3">
    <TransitionGroup name="toast">
      <div
        v-for="toast in toastStore.toasts"
        :key="toast.id"
        class="pointer-events-auto flex items-start gap-3 rounded-xl border p-4 shadow-2xl backdrop-blur-xl animate-scale-in"
        :class="ACCENTS[toast.type] + ' bg-ink-900/90'"
      >
        <svg class="mt-0.5 h-5 w-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path :d="ICONS[toast.type] || ICONS.info" />
        </svg>
        <p class="flex-1 text-sm leading-snug text-slate-100">
          {{ toast.message }}
        </p>
        <button
          class="ml-2 shrink-0 text-slate-400 transition hover:text-white"
          @click="toastStore.dismiss(toast.id)"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M6 6l12 12M18 6L6 18" />
          </svg>
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.25s ease;
}

.toast-enter-from {
  opacity: 0;
  transform: translateY(12px);
}

.toast-leave-to {
  opacity: 0;
  transform: translateX(24px);
}
</style>