<script setup lang="ts">
import type { ChatCitation } from "../../types";
import { fileName } from "../../utils/format";

withDefaults(
  defineProps<{
    citations: ChatCitation[];
  }>(),
  { citations: () => [] }
);

const emit = defineEmits<{
  select: [citation: ChatCitation];
}>();

const percent = (score: number): string => `${Math.round(score * 100)}%`;
</script>

<template>
  <div v-if="citations.length" class="mt-2.5 flex flex-wrap gap-1.5">
    <span class="self-center text-[10px] font-semibold tracking-wide text-slate-500 uppercase">
      Sources
    </span>

    <button
      v-for="(citation, index) in citations"
      :key="`${citation.path}:${citation.start_line}:${index}`"
      class="chip group max-w-full border-white/10 bg-white/[0.04] text-slate-300 transition hover:border-indigo-400/40 hover:text-indigo-200"
      :title="`${citation.path}:${citation.start_line}-${citation.end_line} · ${percent(citation.score)} match`"
      @click="emit('select', citation)"
    >
      <svg
        class="h-3 w-3 shrink-0 text-slate-500 group-hover:text-indigo-300"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M7 3h7l5 5v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zm7 0v5h5"></path>
      </svg>

      <span class="truncate font-mono text-[11px]">
        {{ fileName(citation.path) }}
      </span>
      <span class="shrink-0 font-mono text-[10px] text-slate-500">
        {{ citation.start_line }}–{{ citation.end_line }}
      </span>
    </button>
  </div>
</template>
