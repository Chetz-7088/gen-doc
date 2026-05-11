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
  <RepoInput @loaded="handleLoaded" />

  <TreeView
    v-if="tree"
    :tree="tree"
    :url="repoUrl"
  />
</template>