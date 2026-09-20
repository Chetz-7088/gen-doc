<script setup lang="ts">
import { ref } from "vue";
import { getRepoTree } from "../services/api";

const repoUrl = ref("");
const loading = ref(false);

const emit = defineEmits(["loaded"]);

const loadRepo = async () => {
  loading.value = true;

  console.log(repoUrl.value);

  try {
    const res = await getRepoTree(repoUrl.value);

    console.log(res);
  
    emit("loaded", {
      tree: res.data.tree,
      url: repoUrl.value
    });
  } catch (error) {
    console.error("Error loading repo:", error);
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <div class="flex gap-4 mb-6">
    <input v-model="repoUrl" placeholder="Enter repository URL"
      class="flex-1 border rounded-xl px-4 py-3 outline-none focus:ring-2 focus:ring-blue-500" />

    <button @click="loadRepo" :disabled="loading"
      class="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-xl transition">
      {{ loading ? "Loading..." : "Load Repo" }}
    </button>
  </div>
</template>