<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import type { RepoTree } from "../types";
import { repoService } from "../services/repo.service";
import { reportService } from "../services/report.service";
import { extractError } from "../services/http";
import { useToastStore } from "../stores/toast";
import { repoDisplayName, repoHost } from "../utils/format";
import FileTree from "../components/ui/FileTree.vue";
import AppSpinner from "../components/ui/AppSpinner.vue";

const router = useRouter();
const toast = useToastStore();

const url = ref("");
const tree = ref<RepoTree | null>(null);
const selected = ref<string[]>([]);
const indexForChat = ref(true);

const loading = ref(false);
const generating = ref(false);
const error = ref("");

const treeRef = ref<InstanceType<typeof FileTree> | null>(null);

const EXAMPLES = [
  "https://github.com/fastapi/fastapi",
  "https://github.com/microsoft/TypeScript",
  "https://github.com/pallets/flask",
];

const loadRepo = async () => {
  const target = url.value.trim();

  if (!target) {
    error.value = "Please enter a repository URL.";
    return;
  }

  loading.value = true;
  error.value = "";

  try {
    const { data } = await repoService.getTree(target);

    tree.value = data.tree;
    selected.value = [];
  } catch (err) {
    error.value = extractError(err, "Could not load repository.");
  } finally {
    loading.value = false;
  }
};

const pickExample = (example: string) => {
  url.value = example;
  void loadRepo();
};

const selectAll = () => treeRef.value?.selectAll();
const clearSelection = () => treeRef.value?.clear();

const generate = async () => {
  if (generating.value || selected.value.length === 0) {
    return;
  }

  generating.value = true;

  try {
    const { data } = await reportService.create(
      url.value.trim(),
      selected.value,
      indexForChat.value
    );

    toast.success(
      indexForChat.value
        ? "Report queued — code chat indexing will start after docs are ready."
        : "Report queued — we’ll let you know when it’s ready."
    );

    await router.push({ name: "report", params: { id: data.report_id } });
  } catch (err) {
    toast.error(extractError(err, "Could not create report."));
  } finally {
    generating.value = false;
  }
};
</script>

<template>
  <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6">
    <header class="mb-8">
      <h1 class="text-3xl font-bold tracking-tight text-white">Analyze a repository</h1>
      <p class="mt-2 text-slate-400">
        Paste a repo URL, pick files, and generate production-ready documentation.
      </p>
    </header>

    <!-- URL input -->
    <div v-if="!tree || loading" class="card p-6 sm:p-8">
      <form class="flex flex-col gap-3 sm:flex-row" @submit.prevent="loadRepo">
        <div class="relative flex-1">
          <svg
            class="pointer-events-none absolute top-1/2 left-4 h-4 w-4 -translate-y-1/2 text-slate-500"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.9a3.4 3.4 0 0 0-1-2.6c2.7-.3 5.5-1.3 5.5-5.8a4.5 4.5 0 0 0-1.2-3.2 4.2 4.2 0 0 0-.1-3.2s-1-.3-3.3 1.2a11.5 11.5 0 0 0-6 0C10.1 2.1 9 2.4 9 2.4a4.2 4.2 0 0 0-.1 3.2A4.5 4.5 0 0 0 7.7 8.7c0 4.5 2.8 5.5 5.5 5.8a3.4 3.4 0 0 0-1 2.6V19"></path>
          </svg>
          <input
            v-model="url"
            type="url"
            placeholder="https://github.com/owner/repo"
            class="input pl-11"
            :disabled="loading"
          />
        </div>

        <button type="submit" class="btn-primary btn-lg" :disabled="loading">
          <svg
            v-if="loading"
            class="h-4 w-4 animate-spin"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="3"
          >
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
            <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
          </svg>
          {{ loading ? "Cloning repo..." : "Load repository" }}
        </button>
      </form>

      <div v-if="error" class="mt-4 rounded-xl border border-rose-400/25 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
        {{ error }}
      </div>

      <div class="mt-6">
        <p class="mb-2 text-xs font-medium tracking-wide text-slate-500 uppercase">
          Try an example
        </p>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="example in EXAMPLES"
            :key="example"
            class="chip hover:border-indigo-400/40 hover:text-indigo-300"
            :disabled="loading"
            @click="pickExample(example)"
          >
            {{ example.replace('https://github.com/', '') }}
          </button>
        </div>
      </div>

      <AppSpinner v-if="loading" size="sm" label="Shallow-cloning the repository…" />
    </div>

    <!-- Workspace -->
    <div v-else class="grid gap-6 lg:grid-cols-3">
      <!-- File tree -->
      <div class="card flex flex-col lg:col-span-2">
        <div class="flex items-center justify-between gap-3 border-b border-white/10 px-5 py-4">
          <div class="flex min-w-0 items-center gap-3">
            <span class="chip shrink-0 border-sky-400/25 bg-sky-500/10 text-sky-300">
              <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.9a3.4 3.4 0 0 0-1-2.6c2.7-.3 5.5-1.3 5.5-5.8a4.5 4.5 0 0 0-1.2-3.2 4.2 4.2 0 0 0-.1-3.2s-1-.3-3.3 1.2a11.5 11.5 0 0 0-6 0C10.1 2.1 9 2.4 9 2.4a4.2 4.2 0 0 0-.1 3.2A4.5 4.5 0 0 0 7.7 8.7c0 4.5 2.8 5.5 5.5 5.8a3.4 3.4 0 0 0-1 2.6V19"></path>
              </svg>
              {{ repoDisplayName(url) }}
            </span>
            <span class="hidden truncate font-mono text-xs text-slate-500 sm:block">
              {{ repoHost(url) }}
            </span>
          </div>

          <div class="flex shrink-0 items-center gap-2">
            <button class="btn-outline btn-sm" @click="selectAll">Select all</button>
            <button class="btn-ghost btn-sm" @click="clearSelection">Clear</button>
            <button class="btn-ghost btn-sm" @click="tree = null">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M19 12H5M12 19l-7-7 7-7"></path>
              </svg>
              New repo
            </button>
          </div>
        </div>

        <div class="code-scroll max-h-[70vh] overflow-y-auto p-4">
          <FileTree v-model="selected" ref="treeRef" :tree="tree" />
        </div>
      </div>

      <!-- Selection summary -->
      <div class="card flex h-fit flex-col p-5 lg:sticky lg:top-20">
        <h2 class="text-sm font-semibold tracking-wide text-slate-400 uppercase">
          Selection
        </h2>

        <p class="mt-3 text-3xl font-bold text-white">
          {{ selected.length }}
          <span class="text-base font-medium text-slate-500">
            files selected
          </span>
        </p>

        <div class="code-scroll mt-4 max-h-56 space-y-1.5 overflow-y-auto pr-1">
          <p v-if="selected.length === 0" class="text-sm text-slate-500">
            Nothing selected yet. Tick a few files — or folders — in the tree.
          </p>

          <div
            v-for="path in [...selected].sort()"
            :key="path"
            class="flex items-center gap-2 rounded-lg bg-white/[0.03] px-3 py-1.5"
          >
            <svg class="h-3.5 w-3.5 shrink-0 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path d="M7 3h7l5 5v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zm7 0v5h5"></path>
            </svg>
            <span class="truncate font-mono text-xs text-slate-300">{{ path }}</span>
          </div>
        </div>

        <label class="mt-5 flex cursor-pointer items-start gap-3 rounded-xl border border-white/10 bg-white/[0.03] px-3.5 py-3">
          <input
            v-model="indexForChat"
            type="checkbox"
            class="mt-0.5 h-4 w-4 rounded border-white/20 bg-transparent text-indigo-500 focus:ring-indigo-400/40"
          />
          <span class="min-w-0">
            <span class="block text-sm font-medium text-slate-200">Build code chat index</span>
            <span class="mt-0.5 block text-xs leading-relaxed text-slate-500">
              After documentation completes, index this repo locally with Ollama + Qdrant so you can ask questions with file citations.
            </span>
          </span>
        </label>

        <button
          class="btn-primary btn-lg mt-5 w-full"
          :disabled="selected.length === 0 || generating"
          @click="generate"
        >
          <svg
            v-if="generating"
            class="h-4 w-4 animate-spin"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="3"
          >
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
            <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
          </svg>
          {{ generating ? "Queuing report…" : "Generate documentation" }}
        </button>

        <p class="mt-3 text-center text-xs text-slate-500">
          Runs in the background — you can leave this page.
        </p>
      </div>
    </div>
  </div>
</template>