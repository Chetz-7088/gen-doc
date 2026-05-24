<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { useRoute } from "vue-router";
import { marked } from "marked";
import { getFiles, analyzeRepo } from "../services/api";

const route = useRoute();

const files = ref<Record<string, string>>({});
const loading = ref(true);
const analyzing = ref(true);

const selectedFile = ref<string | null>(null);

const fileSummaries = ref<string[]>([]);

const finalAnalysis = ref("");

const renderedFinalAnalysis = computed(() =>
  marked(finalAnalysis.value)
)

onMounted(async () => {
  try {
    const url = route.query.url as string;
    const paths = JSON.parse(route.query.paths as string);

    const filesRes = await getFiles(url, paths);

    files.value = filesRes.data;

    selectedFile.value = Object.keys(files.value)[0] || null;

    loading.value = false;

    const analysisRes = await analyzeRepo(url, paths);

    fileSummaries.value = analysisRes.data.file_summaries;

    finalAnalysis.value = analysisRes.data.final_analysis;

    analyzing.value = false;
  } catch (err) {
    console.error(err);

    loading.value = false;
    analyzing.value = false;
  }
});
</script>

<template>
  <div class="max-w-[1600px] mx-auto p-8">

    <h1 class="text-4xl font-bold mb-8">
      Repository Analysis
    </h1>

    <div v-if="loading">
      Loading files...
    </div>

    <div v-else class="grid grid-cols-12 gap-6">

      <!-- FILE LIST -->

      <div class="col-span-3">

        <div class="bg-white rounded-2xl shadow p-4">

          <h2 class="text-xl font-bold mb-4">
            Selected Files
          </h2>

          <div v-for="(content, path) in files" :key="path" @click="selectedFile = path"
            class="p-4 rounded-xl cursor-pointer mb-3 border transition hover:bg-gray-100 break-all" :class="selectedFile === path
                ? 'bg-blue-100 border-blue-500'
                : ''
              ">
            {{ path }}
          </div>

        </div>

      </div>

      <!-- CODE VIEWER -->

      <div class="col-span-5">

        <div class="bg-gray-900 text-green-400 rounded-2xl shadow p-6 overflow-auto h-[750px]">

          <h2 class="text-white mb-4 font-bold">
            {{ selectedFile || "No file selected" }}
          </h2>

          <pre class="whitespace-pre-wrap text-sm">
{{ selectedFile ? files[selectedFile] : "" }}
          </pre>

        </div>

      </div>

      <!-- AI ANALYSIS -->

      <div class="col-span-4">

        <div class="bg-white rounded-2xl shadow p-6 h-[750px] overflow-auto">

          <h2 class="text-2xl font-bold mb-6">
            AI Analysis
          </h2>

          <div v-if="analyzing">
            Analyzing repository...
          </div>

          <div v-else>

            <!-- FILE SUMMARIES -->

            <div class="mb-8">

              <h3 class="text-xl font-bold mb-4">
                File Summaries
              </h3>

              <div v-for="(summary, index) in fileSummaries" :key="index" class="mb-6 p-4 border rounded-xl bg-gray-50">
                <pre class="whitespace-pre-wrap text-sm">
{{ summary }}
                </pre>
              </div>

            </div>

            <!-- FINAL ANALYSIS -->

            <div>

              <h3 class="text-xl font-bold mb-4">
                Architecture Analysis
              </h3>

              <div class="prose max-w-none" v-html="renderedFinalAnalysis" />

            </div>

          </div>

        </div>

      </div>

    </div>

  </div>
</template>