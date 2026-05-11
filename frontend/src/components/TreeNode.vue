<script setup lang="ts">
import TreeNode from "./TreeNode.vue";

defineProps<{
  node: any;
  path: string;
}>();

const emit = defineEmits(["toggle"]);
</script>

<template>
  <li v-for="(value, key) in node" :key="key">
    <div>
      <input
        type="checkbox"
        @change="emit('toggle', path + key, value)"
      />
      {{ key }}
    </div>

    <ul v-if="value._type === 'folder'">
      <TreeNode
        :node="value.children"
        :path="path + key + '/'"
        @toggle="(path, node) => emit('toggle', path, node)"
      />
    </ul>
  </li>
</template>