<script setup lang="ts">
import { ref } from "vue";
import { getRepoTree } from "../services/api";

const repoUrl = ref("");
const loading = ref(false);

const emit = defineEmits(["loaded"]);

const loadRepo = async () => {
  loading.value = true;

  console.log(repoUrl.value);

  const res = await getRepoTree(repoUrl.value);

  emit("loaded", {
    tree: res.data.tree,
    url: repoUrl.value
  });

  loading.value = false;
};
</script>

<template>
  <div>
    <input v-model="repoUrl" placeholder="Enter repo URL" />
    <button @click="loadRepo" :disabled="loading">
      {{ loading ? "Loading..." : "Load Repo" }}
    </button>
  </div>
</template>