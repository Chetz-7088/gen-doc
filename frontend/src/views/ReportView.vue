<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { AiLogEntry, Report } from "../types";
import { reportService } from "../services/report.service";
import { extractError } from "../services/http";
import { useToastStore } from "../stores/toast";
import { usePolling } from "../composables/usePolling";
import { fileName, repoDisplayName, shortId } from "../utils/format";
import { formatDateTime, timeAgo } from "../utils/time";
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
const analyzing = ref(false);

const activePath = ref<string | null>(null);
const activeTab = ref<"documented" | "original">("documented");
const viewTab = ref<"code" | "analysis">("code");

const logOpen = ref<Set<string>>(new Set());

const aiLog = computed(() => report.value?.ai_log ?? []);

const phaseLabel = (phase: string): string => {
  switch (phase) {
    case "document":
      return "Documentation";
    case "analysis-chunk":
      return "Analysis · chunk";
    case "analysis-merge":
      return "Analysis · merge";
    case "analysis-final":
      return "Analysis · final";
    default:
      return phase;
  }
};

const tokensText = (entry: AiLogEntry): string => {
  const parts: string[] = [];

  if (entry.estimated_tokens) {
    parts.push(`est ${entry.estimated_tokens}`);
  }

  if (entry.actual_tokens) {
    parts.push(`used ${entry.actual_tokens}`);
  }

  return parts.join(" · ") || "tokens unknown";
};

const toggleLog = (logId: string) => {
  const next = new Set(logOpen.value);

  if (next.has(logId)) {
    next.delete(logId);
  } else {
    next.add(logId);
  }

  logOpen.value = next;
};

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

  analyzing.value = data.status === "analyzing";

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

const hasDocResults = computed(() => documentedFiles.value.length > 0);

const progress = computed(() => report.value?.progress);

const isAnalyzing = computed(() => status.value === "analyzing");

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

const allDocumented = computed(
  () =>
    documentedFiles.value.length > 0 &&
    completedCount.value === documentedFiles.value.length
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

const downloadAnalysis = () => {
  const current = report.value;

  if (!current?.final_analysis) {
    return;
  }

  const blob = new Blob([current.final_analysis], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `${repoDisplayName(current.repo_url).replace(/[^\w.-]+/g, "-")}-architecture-analysis.md`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
};

const analysisFailed = computed(
  () => report.value?.analysis_status === "failed"
);

const analysisError = computed(() => report.value?.analysis_error);

const showAnalysisCard = computed(
  () =>
    !isAnalyzing.value &&
    status.value === "completed" &&
    !report.value?.final_analysis &&
    (report.value?.analysis_status === "pending" ||
      report.value?.analysis_status === "failed" ||
      report.value?.analysis_status == null)
);

const pickFile = (path: string) => {
  activePath.value = path;
  activeTab.value = "documented";
  viewTab.value = "code";
};

const runAnalysis = async () => {
  if (analyzing.value) {
    return;
  }

  analyzing.value = true;
  viewTab.value = "analysis";

  try {
    await reportService.analyze(reportId);

    toast.success("Architecture analysis started.");

    await loadReport();
    start();
  } catch (err) {
    toast.error(extractError(err, "Could not start analysis."));
    analyzing.value = false;
  }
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

      <!-- Waiting / no results yet -->
      <div v-if="!isDone && !hasDocResults" class="card p-8">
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
            Cloning, reading and rewriting files in order — completed files appear
            here as they finish.
          </p>
        </div>

        <div class="mx-auto mt-8 w-full max-w-xl space-y-3">
          <div class="shimmer h-12 rounded-xl"></div>
          <div class="shimmer h-12 rounded-xl"></div>
          <div class="shimmer h-12 rounded-xl"></div>
        </div>
      </div>

      <!-- Report failed entirely (clone/read crash) -->
      <div v-else-if="status === 'failed'" class="card p-8">
        <h2 class="text-lg font-semibold text-rose-300">Report failed</h2>
        <p class="mt-2 text-sm text-slate-400">
          The repository could not be cloned or read. Please check the URL and try again.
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

      <!-- Workspace: live during processing, full view once done -->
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

            <div v-if="!isDone && progress" class="mt-3">
              <p class="text-xs text-slate-400">
                {{ progress.completed }} of {{ progress.total }} files documented
              </p>
              <div class="mt-1 h-1.5 overflow-hidden rounded-full bg-white/10">
                <div
                  class="h-full rounded-full bg-indigo-400 transition-all"
                  :style="{
                    width: `${progress.total ? (progress.completed / progress.total) * 100 : 0}%`,
                  }"
                ></div>
              </div>
              <p v-if="progress.current_file" class="mt-1 truncate font-mono text-[10px] text-amber-300/80">
                documenting {{ progress.current_file }}…
              </p>
            </div>
          </div>

          <div class="code-scroll max-h-[62vh] overflow-y-auto p-2">
            <p v-if="documentedFiles.length === 0" class="px-2.5 py-2 text-sm text-slate-500">
              No files documented yet.
            </p>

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
              :title="file.path"
            >
              <span
                class="mt-0.5 h-2 w-2 shrink-0 rounded-full"
                :class="
                  file.status === 'completed'
                    ? 'bg-emerald-400'
                    : 'bg-rose-400'
                "
              ></span>
              <span class="min-w-0 flex-1 flex-col">
                <span class="block truncate font-mono text-xs font-medium text-slate-200">
                  {{ fileName(file.path) }}
                </span>
                <span class="block truncate font-mono text-[10px] text-slate-500">
                  {{ file.path }}
                </span>
              </span>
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
                :class="[
                  viewTab === 'analysis'
                    ? 'bg-indigo-500/80 text-white'
                    : 'text-slate-400 hover:text-white',
                  !allDocumented ? 'opacity-60' : '',
                ]"
                :disabled="!allDocumented"
                @click="viewTab = 'analysis'"
              >
                <span class="flex items-center gap-1.5">
                  <svg
                    v-if="!allDocumented"
                    class="h-3 w-3"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                  </svg>
                  Architecture analysis
                </span>
              </button>
            </div>

            <span class="chip ml-auto hidden text-indigo-300 sm:inline-flex">AI</span>
          </div>

          <!-- Analysis card: offer the optional repo-level analysis once docs are done -->
          <div v-if="showAnalysisCard" class="card border-indigo-400/20 p-5">
            <div class="flex flex-wrap items-start justify-between gap-4">
              <div class="min-w-0 flex-1">
                <h3 class="text-sm font-semibold text-indigo-300">
                  Architecture analysis
                </h3>
                <p class="mt-1 text-sm text-slate-400">
                  All {{ completedCount }} files are documented. Want a repo-level
                  overview of architecture, data flow and dependencies as well?
                </p>

                <p
                  v-if="analysisFailed"
                  class="mt-3 rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
                >
                  Previous analysis failed: {{ analysisError }}
                </p>
              </div>
            </div>

            <button
              class="btn-primary btn-md mt-4"
              :disabled="analyzing || !allDocumented"
              @click="runAnalysis"
            >
              {{ analyzing ? "Starting…" : "Run architecture analysis" }}
            </button>
          </div>

          <!-- Code view -->
          <template v-if="viewTab === 'code'">
            <div
              v-if="activeDocumented?.status === 'failed'"
              class="card border-rose-400/25 p-6 text-sm text-rose-300"
            >
              This file failed to document:
              <span class="mt-1 block">{{ activeDocumented.error }}</span>
            </div>

            <div
              v-else-if="!activeDocumented"
              class="card p-6 text-sm text-slate-500"
            >
              No file selected yet — pick one from the list.
            </div>

            <CodeViewer
              v-else
              :code="codeContent"
              :path="activePath ?? ''"
            >
              <template #actions>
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
              </template>
            </CodeViewer>
          </template>

          <!-- Analysis view -->
          <div v-else class="card">
            <!-- Live AI activity while computing (disappears once the final analysis is ready) -->
            <div
              v-if="(isAnalyzing || analysisFailed) && aiLog.length > 0"
              class="p-4"
            >
              <div class="flex items-center justify-between gap-3">
                <h3 class="flex items-center gap-2 text-sm font-semibold tracking-wide text-slate-300 uppercase">
                  <svg
                    v-if="isAnalyzing"
                    class="h-3.5 w-3.5 animate-spin text-sky-400"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="3"
                  >
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
                    <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
                  </svg>
                  <svg v-else class="h-3.5 w-3.5 text-rose-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="8" x2="12" y2="12"></line>
                    <line x1="12" y1="16" x2="12.01" y2="16"></line>
                  </svg>
                  AI activity
                </h3>
                <span class="text-xs text-slate-500">{{ aiLog.length }} call(s)</span>
              </div>

              <div
                v-if="analysisFailed"
                class="mt-3 rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
              >
                Analysis failed: {{ analysisError }}
              </div>

              <div class="code-scroll mt-3 max-h-80 space-y-2 overflow-y-auto">
                <div
                  v-for="entry in [...aiLog].reverse()"
                  :key="entry._log_id"
                  class="rounded-lg border border-white/10 bg-white/[0.02] px-3 py-2"
                >
                  <button
                    class="flex w-full items-center gap-2 text-left"
                    @click="toggleLog(entry._log_id)"
                  >
                    <span
                      v-if="entry.status === 'started'"
                      class="h-2 w-2 shrink-0 animate-pulse rounded-full bg-sky-400"
                    ></span>
                    <span
                      v-else-if="entry.status === 'success'"
                      class="h-2 w-2 shrink-0 rounded-full bg-emerald-400"
                    ></span>
                    <span
                      v-else
                      class="h-2 w-2 shrink-0 rounded-full bg-rose-400"
                    ></span>

                    <span class="min-w-0">
                      <span class="block truncate font-mono text-xs font-medium text-slate-200">
                        {{ phaseLabel(entry.phase) }}
                        <span class="font-normal text-slate-400">· {{ entry.detail }}</span>
                      </span>
                      <span class="mt-0.5 block truncate font-mono text-[10px] text-slate-500">
                        {{ tokensText(entry) }} · {{ entry.model }} · {{ timeAgo(entry.timestamp) }}
                      </span>
                    </span>
                  </button>

                  <div v-if="logOpen.has(entry._log_id)" class="mt-2 space-y-2 border-t border-white/10 pt-2">
                    <details v-if="entry.prompt" class="group">
                      <summary class="cursor-pointer text-xs font-semibold text-indigo-300 select-none">
                        View request
                      </summary>
                      <pre class="code-scroll max-h-60 overflow-y-auto rounded-lg bg-black/40 p-3 font-mono text-[11px] leading-relaxed whitespace-pre-wrap break-words text-slate-300">{{ entry.prompt }}</pre>
                    </details>

                    <details v-if="entry.response" class="group">
                      <summary class="cursor-pointer text-xs font-semibold text-emerald-300 select-none">
                        View response
                      </summary>
                      <pre class="code-scroll max-h-60 overflow-y-auto rounded-lg bg-black/40 p-3 font-mono text-[11px] leading-relaxed whitespace-pre-wrap break-words text-slate-300">{{ entry.response }}</pre>
                    </details>

                    <div v-if="entry.error" class="rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                      {{ entry.error }}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div
              v-else-if="isAnalyzing"
              class="flex items-center gap-3 p-6 text-sm text-sky-200"
            >
              <svg class="h-4 w-4 shrink-0 animate-spin text-sky-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
                <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
              </svg>
              Architecture analysis in progress — building the repo overview…
            </div>

            <div
              v-else
              class="code-scroll max-h-[74vh] overflow-y-auto px-6 py-8 sm:px-10 sm:py-10"
            >
              <div class="mx-auto max-w-[75ch]">
                <div
                  v-if="report.final_analysis"
                  class="mb-6 flex items-center justify-end"
                >
                  <button class="btn-ghost btn-sm" @click="downloadAnalysis">
                    <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                      <polyline points="7 10 12 15 17 10"></polyline>
                      <line x1="12" y1="15" x2="12" y2="3"></line>
                    </svg>
                  </button>
                </div>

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