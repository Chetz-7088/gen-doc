<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { Report } from "../types";
import { reportService } from "../services/report.service";
import { extractError } from "../services/http";
import { useToastStore } from "../stores/toast";
import { usePolling } from "../composables/usePolling";
import { repoDisplayName, shortId } from "../utils/format";
import { formatDateTime } from "../utils/time";
import { languageForPath } from "../utils/highlight";
import StatusBadge from "../components/ui/StatusBadge.vue";
import AppSpinner from "../components/ui/AppSpinner.vue";
import CodeViewer from "../components/ui/CodeViewer.vue";
import MarkdownView from "../components/ui/MarkdownView.vue";

const route = useRoute();
const router = useRouter();
const toast = useToastStore();

const reportId = route.params.id as string;

const report = ref<Report | null>(null);
const loading = ref(true);
const error = ref("");
const deleting = ref(false);

const activePath = ref<string | null>(null);
const activeTab = ref<"documented" | "original">("documented");
const viewTab = ref<"code" | "analysis">("code");

const { start } = usePolling(
  async () => {
    try {
      return await loadReport();
    } catch {
      return true;
    }
  },
  3000
);

async function loadReport(): Promise<boolean> {
  const { data } = await reportService.get(reportId);

  report.value = data;

  const done = data.status === "completed" || data.status === "failed";

  if (!activePath.value) {
    const first = data.file_summaries.find(
      (file) => file.status === "completed" && file.content
    );

    activePath.value = first?.path ?? data.file_summaries[0]?.path ?? null;
  }

  return done;
}

onMounted(async () => {
  try {
    loading.value = true;

    const done = await loadReport();

    if (!done) {
      start();
    }
  } catch (err) {
    error.value = extractError(err, "Could not load this report.");
  } finally {
    loading.value = false;
  }
});

const status = computed(() => report.value?.status ?? "queued");

const isDone = computed(() => {
  const current = status.value;
  return current === "completed" || current === "failed";
});

const documentedFiles = computed(() => report.value?.file_summaries ?? []);

const activeDocumented = computed(() =>
  documentedFiles.value.find((f) => f.path === activePath.value)
);

const activeOriginal = computed(() =>
  (report.value?.files ?? []).find((f) => f.path === activePath.value)?.content
);

const completedCount = computed(
  () => documentedFiles.value.filter((f) => f.status === "completed").length
);

const failedCount = computed(
  () => documentedFiles.value.filter((f) => f.status === "failed").length
);

const codeContent = computed(() => {
  if (!activePath.value) {
    return "";
  }

  return activeTab.value === "documented"
    ? activeDocumented.value?.content ?? ""
    : activeOriginal.value ?? "";
});

const codeLanguage = computed(() =>
  activePath.value ? languageForPath(activePath.value) : undefined
);

const hasOriginal = computed(
  () => typeof activeOriginal.value === "string"
);

const pickFile = (path: string) => {
  activePath.value = path;
  activeTab.value = "documented";
  viewTab.value = "code";
};

const remove = async () => {
  if (deleting.value) {
    return;
  }

  if (!window.confirm("Delete this report and its generated files?")) {
    return;
  }

  deleting.value = true;

  try {
    await reportService.remove(reportId);
    toast.success("Report deleted.");
    await router.push({ name: "reports" });
  } catch (err) {
    toast.error(extractError(err, "Could not delete report."));
  } finally {
    deleting.value = false;
  }
};
</script>

<template>
  <div class="mx-auto max-w-7xl px-4 py-8 sm:px-6">
    <AppSpinner v-if="loading" label="Loading report…" />

    <div v-else-if="error" class="card p-6 text-sm text-rose-300">
      {{ error }}
    </div>

    <template v-else-if="report">
      <!-- Header -->
      <div class="mb-6 flex flex-wrap items-center gap-4">
        <router-link :to="{ name: 'reports' }" class="btn-ghost btn-sm">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M19 12H5M12 19l-7-7 7-7"></path>
          </svg>
          All reports
        </router-link>

        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-3">
            <h1 class="truncate text-2xl font-bold tracking-tight text-white">
              {{ repoDisplayName(report.repo_url) }}
            </h1>
            <StatusBadge :status="status" />
          </div>
          <p class="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 font-mono text-xs text-slate-500">
            <span>{{ report.repo_url }}</span>
            <span>ID · {{ shortId(report._id) }}</span>
            <span v-if="report.created_at">Created {{ formatDateTime(report.created_at) }}</span>
            <span v-if="report.completed_at">· Finished {{ formatDateTime(report.completed_at) }}</span>
          </p>
        </div>

        <button class="btn-danger btn-sm" :disabled="deleting" @click="remove">
          <svg v-if="deleting" class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
            <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
          </svg>
          <svg v-else class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 6h18M8 6V4h8v2m1 0l-1 14H8L7 6m3 5v6m4-6v6"></path>
          </svg>
          Delete
        </button>
      </div>

      <!-- Not finished yet -->
      <div v-if="!isDone" class="card p-8">
        <div class="flex flex-col items-center gap-2">
          <StatusBadge :status="status" />
          <h2 class="mt-2 text-lg font-semibold text-white">
            {{
              status === "queued"
                ? "Your report is queued"
                : "DocGen is documenting your repository…"
            }}
          </h2>
          <p class="max-w-md text-center text-sm text-slate-400">
            Cloning, rewriting files and validating output. This page refreshes
            automatically — it usually takes less than a minute.
          </p>
        </div>

        <div class="mx-auto mt-8 w-full max-w-xl space-y-3">
          <div class="shimmer h-12 rounded-xl"></div>
          <div class="shimmer h-12 rounded-xl"></div>
          <div class="shimmer h-12 rounded-xl"></div>
        </div>
      </div>

      <!-- Failed -->
      <div v-else-if="status === 'failed'" class="card p-8">
        <h2 class="text-lg font-semibold text-rose-300">Report failed</h2>
        <p class="mt-2 text-sm text-slate-400">
          The repository could not be documented. Check the files below for error details.
        </p>

        <div v-if="failedCount > 0" class="mt-6 space-y-2">
          <div
            v-for="file in documentedFiles.filter((f) => f.status === 'failed')"
            :key="file.path"
            class="rounded-xl border border-rose-400/20 bg-rose-500/5 p-4"
          >
            <p class="font-mono text-sm text-slate-200">{{ file.path }}</p>
            <p class="mt-1 text-sm text-rose-300/80">{{ file.error }}</p>
          </div>
        </div>
      </div>

      <!-- Completed workspace -->
      <div v-else class="grid gap-6 lg:grid-cols-12">
        <!-- File list -->
        <aside class="card flex h-fit flex-col lg:sticky lg:top-20 lg:col-span-3">
          <div class="border-b border-white/10 px-4 py-3">
            <div class="flex items-center justify-between">
              <h2 class="text-sm font-semibold tracking-wide text-slate-300 uppercase">
                Files
              </h2>
              <span class="text-xs text-slate-500">{{ documentedFiles.length }}</span>
            </div>

            <div class="mt-3 flex gap-2">
              <span class="chip border-emerald-400/25 bg-emerald-500/10 text-emerald-300">
                {{ completedCount }} ok
              </span>
              <span
                v-if="failedCount > 0"
                class="chip border-rose-400/25 bg-rose-500/10 text-rose-300"
              >
                {{ failedCount }} failed
              </span>
            </div>
          </div>

          <div class="code-scroll max-h-[62vh] overflow-y-auto p-2">
            <button
              v-for="file in documentedFiles"
              :key="file.path"
              class="group flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left transition"
              :class="
                file.path === activePath
                  ? 'bg-indigo-500/15 text-white'
                  : 'hover:bg-white/5 text-slate-300'
              "
              @click="pickFile(file.path)"
            >
              <span
                class="mt-0.5 h-2 w-2 shrink-0 rounded-full"
                :class="
                  file.status === 'completed'
                    ? 'bg-emerald-400'
                    : 'bg-rose-400'
                "
              ></span>
              <span class="min-w-0 truncate font-mono text-xs">{{ file.path }}</span>
            </button>
          </div>
        </aside>

        <!-- Main workspace -->
        <div class="flex flex-col gap-3 lg:col-span-9">
          <!-- Primary tabs -->
          <div class="card flex items-center gap-2 px-3 py-2.5">
            <div class="flex shrink-0 gap-1 rounded-lg bg-white/5 p-1">
              <button
                class="rounded-md px-3.5 py-1.5 text-xs font-semibold transition"
                :class="
                  viewTab === 'code'
                    ? 'bg-indigo-500/80 text-white'
                    : 'text-slate-400 hover:text-white'
                "
                @click="viewTab = 'code'"
              >
                Documented code
              </button>
              <button
                class="rounded-md px-3.5 py-1.5 text-xs font-semibold transition"
                :class="
                  viewTab === 'analysis'
                    ? 'bg-indigo-500/80 text-white'
                    : 'text-slate-400 hover:text-white'
                "
                @click="viewTab = 'analysis'"
              >
                Architecture analysis
              </button>
            </div>

            <span class="chip ml-auto hidden text-indigo-300 sm:inline-flex">AI</span>
          </div>

          <!-- Code view -->
          <template v-if="viewTab === 'code'">
            <div class="card flex items-center justify-between gap-3 px-4 py-2.5">
              <span class="min-w-0 truncate font-mono text-xs text-slate-400">
                {{ activePath || "Select a file" }}
              </span>

              <div class="flex shrink-0 gap-1 rounded-lg bg-white/5 p-1">
                <button
                  class="rounded-md px-3 py-1 text-xs font-semibold transition"
                  :class="
                    activeTab === 'documented'
                      ? 'bg-indigo-500/80 text-white'
                      : 'text-slate-400 hover:text-white'
                  "
                  @click="activeTab = 'documented'"
                >
                  Documented
                </button>
                <button
                  class="rounded-md px-3 py-1 text-xs font-semibold transition"
                  :class="
                    activeTab === 'original'
                      ? 'bg-indigo-500/80 text-white'
                      : 'text-slate-400 hover:text-white'
                  "
                  :disabled="!hasOriginal && activePath !== null"
                  @click="activeTab = 'original'"
                >
                  Original
                </button>
              </div>
            </div>

            <div
              v-if="activeDocumented?.status === 'failed'"
              class="card border-rose-400/25 p-6 text-sm text-rose-300"
            >
              This file failed to document:
              <span class="mt-1 block">{{ activeDocumented.error }}</span>
            </div>

            <CodeViewer
              v-else
              :code="codeContent"
              :path="activePath ?? ''"
            />
          </template>

          <!-- Analysis view -->
          <div v-else class="card">
            <div class="code-scroll max-h-[74vh] overflow-y-auto px-6 py-8 sm:px-10 sm:py-10">
              <div class="mx-auto max-w-[75ch]">
                <MarkdownView
                  v-if="report.final_analysis"
                  :source="report.final_analysis"
                  prose-class="md-prose-lg"
                />

                <p v-else class="text-sm text-slate-500">
                  Architecture analysis is empty.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>