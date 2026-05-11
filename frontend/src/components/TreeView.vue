<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import TreeNode from "./TreeNode.vue";

const props = defineProps<{
  tree: any;
  url: string;
}>();

const router = useRouter();
const selected = ref<string[]>([]);

const getAllFiles = (node: any, base: string): string[] => {
  let result: string[] = [];

  for (const key in node) {
    const item = node[key];
    const path = base + key;

    if (item._type === "file") {
      result.push(path);
    }

    if (item._type === "folder") {
      result = result.concat(
        getAllFiles(item.children, path + "/")
      );
    }
  }

  return result;
};

const toggle = (path: string, node: any) => {
  if (node._type === "folder") {
    const files = getAllFiles(node.children, path + "/");
    selected.value = [...new Set([...selected.value, ...files])];
  } else {
    if (selected.value.includes(path)) {
      selected.value = selected.value.filter(p => p !== path);
    } else {
      selected.value.push(path);
    }
  }
};

const goNext = () => {
  router.push({
    path: "/result",
    query: {
      url: props.url,
      paths: JSON.stringify(selected.value)
    }
  });
};
</script>

<template>
  <div>
    <ul>
      <TreeNode :node="tree" path="" @toggle="toggle" />
    </ul>

    <button @click="goNext">Continue</button>
  </div>
</template>