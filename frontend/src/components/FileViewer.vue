<script setup lang="ts">
defineProps<{ files: Record<string, string> }>();
</script>

<template>
  <div>
    <div v-for="(content, path) in files" :key="path">
      <h3>{{ path }}</h3>
      <pre>{{ content }}</pre>
    </div>
  </div>
</template>