<script setup lang="ts">
import type { RepoTree, RepoTreeNode } from "../../types";
import FileTreeNode from "./FileTreeNode.vue";

const props = defineProps<{
  tree: RepoTree;
  modelValue: string[];
}>();

const emit = defineEmits<{
  (e: "update:modelValue", value: string[]): void;
}>();

function filePaths(node: RepoTreeNode, base: string): string[] {
  const out: string[] = [];

  for (const [name, child] of Object.entries(node.children)) {
    const current = base + name;

    if (child._type === "file") {
      out.push(current);
    } else {
      out.push(...filePaths(child, current + "/"));
    }
  }

  return out;
}

function handleToggle(path: string, node: RepoTreeNode, checked: boolean) {
  const paths = node._type === "file" ? [path] : filePaths(node, path + "/");

  let next: string[];

  if (checked) {
    next = [...new Set([...props.modelValue, ...paths])];
  } else {
    const dropped = new Set(paths);
    next = props.modelValue.filter((p) => !dropped.has(p));
  }

  emit("update:modelValue", next);
}

function clear() {
  emit("update:modelValue", []);
}

function selectAll() {
  const all = filePaths({ _type: "folder", children: props.tree }, "");
  emit("update:modelValue", all);
}

defineExpose({ clear, selectAll });
</script>

<template>
  <FileTreeNode
    :node="tree"
    base-path=""
    :selected="props.modelValue"
    @toggle="handleToggle"
  />
</template>