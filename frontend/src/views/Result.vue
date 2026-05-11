<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { getFiles } from "../services/api";
import FileViewer from "../components/FileViewer.vue";

const route = useRoute();

const files = ref<Record<string, string>>({});
const loading = ref(true);

onMounted(async () => {
  const url = route.query.url as string;
  const paths = JSON.parse(route.query.paths as string);

  const res = await getFiles(url, paths);
  files.value = res.data;

  loading.value = false;
});
</script>

<template>
  <div>
    <h2>Selected Files</h2>

    <div v-if="loading">Loading...</div>

    <FileViewer v-else :files="files" />
  </div>
</template>