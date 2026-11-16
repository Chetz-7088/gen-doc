<script setup lang="ts">
import { computed } from "vue";
import type { IndexedRepository, RepositoryStatus } from "../../types";
import IndexProgress from "./IndexProgress.vue";

const props = defineProps<{
  repos: IndexedRepository[];
  activeId: string | null;
  loading: boolean;
  adding: boolean;
  url: string;
  error?: string;
}>();

const emit = defineEmits<{
  "update:url": [value: string];
  select: [repo: IndexedRepository];
  submit: [];
  reindex: [repo: IndexedRepository];
  remove: [repo: IndexedRepository];
}>();

const draft = computed({
  get: () => props.url,
  set: (value: string) => emit("update:url", value),
});

const DOT_CLASSES: Record<RepositoryStatus, string> = {
  queued: "bg-slate-400",
  indexing: "bg-amber-400 animate-pulse",
  ready: "bg-emerald-400",
  failed: "bg-rose-400",
};

const statusLabel = (repo: IndexedRepository): string => {
  if (repo.status === "ready") {
    return "Ready";
  }

  if (repo.status === "failed") {
    return "Failed";
  }

  return repo.status === "indexing" ? "Indexing" : "Queued";
};
</script>

<template>
  <div class="flex min-h-0 flex-col">
    <form class="border-b border-white/10 p-4" @submit.prevent="emit('submit')">
      <label class="text-xs font-semibold tracking-wide text-slate-400 uppercase">
        Index a repository
      </label>

      <div class="mt-2 flex gap-2">
        <input
          v-model="draft"
          type="url"
          class="input px-3 py-2 text-xs"
          placeholder="https://github.com/owner/repo"
          :disabled="adding"
        />
        <button
          type="submit"
          class="btn-primary btn-sm shrink-0"
          :disabled="adding || !draft.trim()"
        >
          <svg
            v-if="adding"
            class="h-3.5 w-3.5 animate-spin"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="3"
          >
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
            <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
          </svg>
          {{ adding ? "…" : "Index" }}
        </button>
      </div>

      <p class="mt-2 text-[10px] leading-relaxed text-slate-500">
        Cloned shallowly and embedded locally. First index can take a few minutes.
      </p>

      <p
        v-if="error"
        class="mt-2 rounded-lg border border-rose-400/20 bg-rose-500/10 px-2.5 py-2 text-[11px] text-rose-300"
      >
        {{ error }}
      </p>
    </form>

    <div class="flex-1 overflow-y-auto p-2">
      <p
        v-if="loading"
        class="px-2.5 py-3 text-xs text-slate-500"
      >
        Loading repositories…
      </p>

      <p
        v-else-if="repos.length === 0"
        class="px-2.5 py-3 text-xs text-slate-500"
      >
        No repositories indexed yet. Add a public repo above.
      </p>

      <div
        v-for="repo in repos"
        :key="repo._id"
        class="group mb-1 cursor-pointer rounded-xl px-3 py-2.5 transition"
        :class="
          repo._id === activeId
            ? 'bg-indigo-500/15 ring-1 ring-indigo-400/25'
            : 'hover:bg-white/5'
        "
        @click="emit('select', repo)"
      >
        <div class="flex items-start gap-2.5">
          <span
            class="mt-1.5 h-2 w-2 shrink-0 rounded-full"
            :class="DOT_CLASSES[repo.status]"
          ></span>

          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-2">
              <p class="truncate text-sm font-medium text-slate-200">
                {{ repo.name }}
              </p>
              <span class="shrink-0 text-[10px] text-slate-500">
                {{ statusLabel(repo) }}
              </span>
            </div>

            <div class="mt-1.5">
              <IndexProgress :repo="repo" compact />
            </div>
          </div>
        </div>

        <div class="mt-2 flex items-center justify-end gap-1">
          <button
            v-if="repo.status === 'failed' || repo.status === 'ready'"
            class="rounded-md px-1.5 py-0.5 text-[10px] font-medium text-slate-500 transition hover:bg-white/10 hover:text-white"
            :title="repo.status === 'failed' ? 'Retry indexing' : 'Re-index'"
            @click.stop="emit('reindex', repo)"
          >
            {{ repo.status === "failed" ? "Retry" : "Re-index" }}
          </button>

          <button
            class="rounded-md px-1.5 py-0.5 text-[10px] font-medium text-slate-600 transition hover:bg-rose-500/10 hover:text-rose-300"
            title="Remove repository index"
            @click.stop="emit('remove', repo)"
          >
            Remove
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
