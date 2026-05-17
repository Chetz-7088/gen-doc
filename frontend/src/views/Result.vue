<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { getFiles } from "../services/api";

const route = useRoute();

const files = ref<Record<string, string>>({});
const loading = ref(true);

const selectedFile = ref<string | null>(null);

onMounted(async () => {
  const url = route.query.url as string;
  const paths = JSON.parse(route.query.paths as string);

  const res = await getFiles(url, paths);

  files.value = res.data;

  selectedFile.value = Object.keys(files.value)[0] || null;

  loading.value = false;
});
</script>

<template>
  <div class="max-w-7xl mx-auto p-8">
    <h1 class="text-4xl font-bold mb-8">
      Selected Files
    </h1>

    <div v-if="loading">
      Loading...
    </div>

    <div v-else class="grid grid-cols-12 gap-6">
      <!-- LEFT -->
      <div class="col-span-4">
        <div class="bg-white rounded-2xl shadow p-4">
          <div v-for="(content, path) in files" :key="path" @click="selectedFile = path"
            class="p-4 rounded-xl cursor-pointer mb-3 border transition hover:bg-gray-100" :class="selectedFile === path
              ? 'bg-blue-100 border-blue-500'
              : ''
              ">
            {{ path }}
          </div>
        </div>
      </div>

      <!-- RIGHT -->
      <div class="col-span-8">
        <div class="bg-gray-900 text-green-400 rounded-2xl shadow p-6 overflow-auto h-[700px]">
          <h2 class="text-white mb-4 font-bold">
            {{ selectedFile || "No file selected" }}
          </h2>

          <pre class="whitespace-pre-wrap">
            {{ selectedFile ? files[selectedFile] : "" }}
          </pre>
        </div>
      </div>
    </div>
  </div>
</template>