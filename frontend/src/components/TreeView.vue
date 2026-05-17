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

const getAllPaths = (
  node: any,
  base: string
): string[] => {
  let result: string[] = [];

  for (const key in node) {
    const item = node[key];
    const current = base + key;

    result.push(current);

    if (item._type === "folder") {
      result = result.concat(
        getAllPaths(item.children, current + "/")
      );
    }
  }

  return result;
};

const toggle = (
  path: string,
  node: any,
  checked: boolean
) => {
  let paths: string[] = [];

  if (node._type === "folder") {
    paths = getAllPaths(
      node.children,
      path + "/"
    );

    paths.push(path);
  } else {
    paths = [path];
  }

  if (checked) {
    selected.value = [
      ...new Set([
        ...selected.value,
        ...paths
      ])
    ];
  } else {
    selected.value =
      selected.value.filter(
        p => !paths.includes(p)
      );
  }
};

const goNext = () => {
  router.push({
    path: "/result",
    query: {
      url: props.url,
      paths: JSON.stringify(
        selected.value.filter(
          p => !p.endsWith("/")
        )
      )
    }
  });
};
</script>

<template>
  <div class="mt-6">
    <TreeNode
      :node="tree"
      path=""
      :selected="selected"
      @toggle="toggle"
    />

    <button
      @click="goNext"
      class="mt-6 bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-xl transition"
    >
      Continue
    </button>
  </div>
</template>