<script setup lang="ts">
import { ref } from "vue";
import RepoInput from "../components/RepoInput.vue";
import TreeView from "../components/TreeView.vue";

const tree = ref(null);
const repoUrl = ref("");

const handleLoaded = (data: any) => {
  tree.value = data.tree;
  repoUrl.value = data.url;
};
</script>

<template>
  <div class="max-w-5xl mx-auto p-8">
    <h1 class="text-4xl font-bold mb-8 text-center">
      Repo Analyzer
    </h1>

    <div class="bg-white rounded-2xl shadow p-6">
      <RepoInput @loaded="handleLoaded" />

      <TreeView v-if="tree" :tree="tree" :url="repoUrl" />
    </div>
  </div>
</template>