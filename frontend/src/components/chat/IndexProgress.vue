<script setup lang="ts">
import { computed } from "vue";
import type { IndexedRepository } from "../../types";

const props = withDefaults(
  defineProps<{
    repo: IndexedRepository;
    compact?: boolean;
  }>(),
  { compact: false }
);

const percent = computed(() => {
  const progress = props.repo.progress;

  if (!progress || !progress.chunks_total) {
    return props.repo.status === "ready" ? 100 : 0;
  }

  return Math.max(
    0,
    Math.min(100, Math.round((progress.chunks_done / progress.chunks_total) * 100))
  );
});
</script>

<template>
  <div
    v-if="repo.status === 'indexing' || repo.status === 'queued'"
    class="space-y-1.5"
  >
    <div class="flex items-center justify-between text-[11px] text-slate-400">
      <span>{{ repo.status === "queued" ? "Queued…" : "Embedding code…" }}</span>
      <span class="font-mono">{{ percent }}%</span>
    </div>

    <div class="h-1.5 overflow-hidden rounded-full bg-white/10">
      <div
        class="h-full rounded-full bg-gradient-to-r from-indigo-400 to-cyan-300 transition-all duration-300"
        :style="{ width: `${percent}%` }"
      ></div>
    </div>

    <template v-if="!compact">
      <p
        v-if="repo.progress?.current_file"
        class="truncate font-mono text-[10px] text-slate-500"
        :title="repo.progress.current_file"
      >
        {{ repo.progress.current_file }}
      </p>
      <p v-if="repo.progress?.chunks_total" class="text-[10px] text-slate-500">
        {{ repo.progress.chunks_done }} / {{ repo.progress.chunks_total }} chunks
      </p>
    </template>
  </div>

  <p
    v-else-if="repo.status === 'failed'"
    class="line-clamp-2 text-[11px] leading-relaxed text-rose-300/90"
    :title="repo.error || 'Indexing failed.'"
  >
    {{ repo.error || "Indexing failed." }}
  </p>

  <p v-else class="text-[11px] text-emerald-300/80">
    {{ repo.file_count.toLocaleString() }} files ·
    {{ repo.chunk_count.toLocaleString() }} chunks
  </p>
</template>
