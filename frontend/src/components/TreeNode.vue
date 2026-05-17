<script setup lang="ts">
import { ref, computed } from "vue";
import TreeNode from "./TreeNode.vue";

const props = defineProps<{
  node: any;
  path: string;
  selected: string[];
}>();

const emit = defineEmits(["toggle"]);

const expanded = ref<Record<string, boolean>>({});

const toggleExpand = (path: string) => {
  expanded.value[path] =
    !expanded.value[path];
};

const isChecked = computed(() => {
  return (path: string) =>
    props.selected.includes(path);
});
</script>

<template>
  <ul>
    <li
      v-for="(value, key) in node"
      :key="key"
      class="ml-2"
    >
      <div
        class="flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-100"
      >
        <!-- Expand/Collapse -->
        <button
          v-if="value._type === 'folder'"
          @click="toggleExpand(path + key)"
          class="w-5 text-gray-500"
        >
          {{
            expanded[path + key]
              ? "▼"
              : "▶"
          }}
        </button>

        <div
          v-else
          class="w-5"
        ></div>

        <!-- Checkbox -->
        <input
          type="checkbox"
          :checked="isChecked(path + key)"
          @change="
            emit(
              'toggle',
              path + key,
              value,
              ($event.target as HTMLInputElement)
                .checked
            )
          "
        />

        <!-- Label -->
        <span
          :class="
            value._type === 'folder'
              ? 'font-semibold text-blue-700'
              : 'text-gray-700'
          "
        >
          {{ key }}
        </span>
      </div>

      <!-- Children -->
      <div
        v-if="
          value._type === 'folder' &&
          expanded[path + key]
        "
        class="ml-5 border-l border-gray-300 pl-2"
      >
        <TreeNode
          :node="value.children"
          :path="path + key + '/'"
          :selected="selected"
          @toggle="
            (
              path,
              node,
              checked
            ) =>
              emit(
                'toggle',
                path,
                node,
                checked
              )
          "
        />
      </div>
    </li>
  </ul>
</template>