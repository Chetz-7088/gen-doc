<script setup lang="ts">
import { computed, ref } from "vue";
import type { RepoTreeNode } from "../../types";
import FileTreeNode from "./FileTreeNode.vue";
import TreeCheckbox from "./TreeCheckbox.vue";

interface Row {
  name: string;
  child: RepoTreeNode;
  path: string;
  isFolder: boolean;
  checked: boolean;
  indeterminate: boolean;
  count: number;
}

const props = defineProps<{
  node: Record<string, RepoTreeNode>;
  basePath: string;
  selected: string[];
}>();

const emit = defineEmits<{
  (e: "toggle", path: string, node: RepoTreeNode, checked: boolean): void;
}>();

const expanded = ref<Record<string, boolean>>({});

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

const rows = computed<Row[]>(() =>
  Object.entries(props.node)
    .filter(([name]) => name !== "_type" && name !== "children")
    .map(([name, child]) => {
      const path = props.basePath + name;

      if (child._type === "file") {
        return {
          name,
          child,
          path,
          isFolder: false,
          checked: props.selected.includes(path),
          indeterminate: false,
          count: 0,
        };
      }

      const descendants = filePaths(child, path + "/");

      const checkedCount = descendants.filter((p) =>
        props.selected.includes(p)
      ).length;

      return {
        name,
        child,
        path,
        isFolder: true,
        checked: descendants.length > 0 && checkedCount === descendants.length,
        indeterminate: checkedCount > 0 && checkedCount < descendants.length,
        count: descendants.length,
      };
    })
);
</script>

<template>
  <ul class="space-y-0.5">
    <li v-for="row in rows" :key="row.name" class="select-none">
      <div
        class="group flex items-center gap-1.5 rounded-lg py-1 pr-2 transition hover:bg-white/5"
      >
        <button
          v-if="row.isFolder"
          class="flex h-5 w-5 shrink-0 items-center justify-center rounded text-slate-500 transition hover:bg-white/10 hover:text-white"
          @click="expanded[row.path] = !expanded[row.path]"
        >
          <svg
            class="h-3 w-3 transition-transform duration-150"
            :class="{ 'rotate-90': expanded[row.path] }"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M9 6l6 6-6 6"></path>
          </svg>
        </button>

        <span v-else class="w-5 shrink-0"></span>

        <TreeCheckbox
          :checked="row.checked"
          :indeterminate="row.indeterminate"
          @change="(checked) => emit('toggle', row.path, row.child, checked)"
        />

        <svg
          v-if="row.isFolder"
          class="h-4 w-4 shrink-0 text-sky-400"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path
            v-if="expanded[row.path]"
            d="M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v3H3V6zm-1 6h20l-2 7a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1l-1-7z"
          ></path>
          <path
            v-else
            d="M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6z"
          ></path>
        </svg>

        <svg
          v-else
          class="h-4 w-4 shrink-0 text-slate-500"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M7 3h7l5 5v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zm7 0v5h5"></path>
        </svg>

        <span
          class="truncate text-[13px]"
          :class="
            row.isFolder
              ? 'font-semibold text-sky-100'
              : 'font-mono text-[12.5px] text-slate-300'
          "
        >
          {{ row.name }}
          <span
            v-if="row.isFolder && row.count"
            class="ml-1 font-sans text-[10px] font-medium text-slate-500"
          >
            {{ row.count }}
          </span>
        </span>
      </div>

      <div
        v-if="row.isFolder && expanded[row.path]"
        class="ml-4 border-l border-white/10 pl-2"
      >
        <FileTreeNode
          :node="row.child.children"
          :base-path="row.path + '/'"
          :selected="props.selected"
          @toggle="(p, n, c) => emit('toggle', p, n, c)"
        />
      </div>
    </li>
  </ul>
</template>