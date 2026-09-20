<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import type { Report } from "../types";
import { reportService } from "../services/report.service";
import { extractError } from "../services/http";
import { useToastStore } from "../stores/toast";
import { repoDisplayName, repoHost } from "../utils/format";
import { timeAgo } from "../utils/time";
import StatusBadge from "../components/ui/StatusBadge.vue";
import AppSpinner from "../components/ui/AppSpinner.vue";
import EmptyState from "../components/ui/EmptyState.vue";

const router = useRouter();
const toast = useToastStore();

const reports = ref<Report[]>([]);
const loading = ref(true);
const error = ref("");
const deletingId = ref<string | null>(null);

const load = async () => {
  loading.value = true;
  error.value = "";

  try {
    const { data } = await reportService.list();
    reports.value = data;
  } catch (err) {
    error.value = extractError(err, "Could not load your reports.");
  } finally {
    loading.value = false;
  }
};

const completedCount = (report: Report) =>
  report.file_summaries.filter((f) => f.status === "completed").length;

const failedCount = (report: Report) =>
  report.file_summaries.filter((f) => f.status === "failed").length;

const openReport = (report: Report) => {
  void router.push({ name: "report", params: { id: report._id } });
};

const remove = async (report: Report) => {
  if (deletingId.value) {
    return;
  }

  if (!window.confirm(`Delete the report for ${repoDisplayName(report.repo_url)}?`)) {
    return;
  }

  deletingId.value = report._id;

  try {
    await reportService.remove(report._id);
    toast.success("Report deleted.");
    await load();
  } catch (err) {
    toast.error(extractError(err, "Could not delete report."));
  } finally {
    deletingId.value = null;
  }
};

onMounted(load);
</script>

<template>
  <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6">
    <header class="mb-8 flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 class="text-3xl font-bold tracking-tight text-white">My Reports</h1>
        <p class="mt-2 text-slate-400">
          Every documentation run, tracked and ready to read.
        </p>
      </div>

      <router-link :to="{ name: 'analyze' }" class="btn-primary btn-md">
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 5v14M5 12h14"></path>
        </svg>
        New analysis
      </router-link>
    </header>

    <AppSpinner v-if="loading" label="Loading your reports…" />

    <div
      v-else-if="error"
      class="card p-6 text-sm text-rose-300"
    >
      {{ error }}
    </div>

    <EmptyState
      v-else-if="reports.length === 0"
      title="No reports yet"
      subtitle="Paste a repository URL to generate your first documentation report."
    >
      <template #action>
        <router-link :to="{ name: 'analyze' }" class="btn-primary btn-md">
          Analyze a repo
        </router-link>
      </template>
    </EmptyState>

    <div v-else class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      <div
        v-for="report in reports"
        :key="report._id"
        class="card card-hover group flex cursor-pointer flex-col p-5"
        @click="openReport(report)"
      >
        <div class="mb-4 flex items-start justify-between gap-2">
          <StatusBadge :status="report.status" />
          <span class="text-xs text-slate-500">{{ timeAgo(report.created_at) }}</span>
        </div>

        <h3 class="truncate text-base font-semibold text-white">
          {{ repoDisplayName(report.repo_url) }}
        </h3>

        <p class="mt-1 truncate font-mono text-xs text-slate-500">
          {{ repoHost(report.repo_url) }}
        </p>

        <div class="mt-4 flex items-center gap-3 text-xs text-slate-400">
          <span class="chip">
            {{ report.selected_files?.length ?? 0 }} selected
          </span>

          <span v-if="report.status === 'completed'" class="chip border-emerald-400/25 bg-emerald-500/10 text-emerald-300">
            {{ completedCount(report) }} documented
          </span>

          <span v-if="failedCount(report) > 0" class="chip border-rose-400/25 bg-rose-500/10 text-rose-300">
            {{ failedCount(report) }} failed
          </span>
        </div>

        <div class="mt-5 flex items-center justify-between border-t border-white/10 pt-4">
          <span class="text-xs text-slate-500">
            {{ report.file_summaries?.length ?? 0 }} file entries
          </span>

          <div class="flex items-center gap-1">
            <button
              class="rounded-lg p-1.5 text-slate-500 transition hover:bg-rose-500/10 hover:text-rose-300 disabled:opacity-40"
              title="Delete report"
              :disabled="deletingId === report._id"
              @click.stop="remove(report)"
            >
              <svg v-if="deletingId === report._id" class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
                <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
              </svg>
              <svg v-else class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M3 6h18M8 6V4h8v2m1 0l-1 14H8L7 6m3 5v6m4-6v6"></path>
              </svg>
            </button>

            <span
              class="flex h-8 w-8 items-center justify-center rounded-lg bg-white/5 text-slate-300 transition group-hover:bg-indigo-500/20 group-hover:text-white"
            >
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M5 12h14M13 6l6 6-6 6"></path>
              </svg>
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>