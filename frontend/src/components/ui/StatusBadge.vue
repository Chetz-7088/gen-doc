<script setup lang="ts">
import { computed } from "vue";
import type { ReportStatus } from "../../types";

const props = defineProps<{
  status: ReportStatus;
}>();

const CONFIG: Record<
  ReportStatus,
  { label: string; classes: string; dot: string; pulse?: boolean }
> = {
  queued: {
    label: "Queued",
    classes: "border-slate-400/20 bg-slate-500/10 text-slate-300",
    dot: "bg-slate-400",
  },
  processing: {
    label: "Processing",
    classes: "border-amber-400/30 bg-amber-500/10 text-amber-300",
    dot: "bg-amber-400",
    pulse: true,
  },
  analyzing: {
    label: "Analyzing",
    classes: "border-sky-400/30 bg-sky-500/10 text-sky-300",
    dot: "bg-sky-400",
    pulse: true,
  },
  completed: {
    label: "Completed",
    classes: "border-emerald-400/30 bg-emerald-500/10 text-emerald-300",
    dot: "bg-emerald-400",
  },
  failed: {
    label: "Failed",
    classes: "border-rose-400/30 bg-rose-500/10 text-rose-300",
    dot: "bg-rose-400",
  },
};

const config = computed(() => CONFIG[props.status] ?? CONFIG.queued);
</script>

<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold"
    :class="config.classes"
  >
    <span
      class="h-1.5 w-1.5 rounded-full"
      :class="[config.dot, config.pulse ? 'animate-pulse' : '']"
    ></span>
    {{ config.label }}
  </span>
</template>