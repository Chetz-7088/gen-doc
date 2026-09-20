<script setup lang="ts">
import { computed } from "vue";
import { marked } from "marked";
import { escapeHtml } from "../../utils/format";

const props = withDefaults(
  defineProps<{
    source: string;
    proseClass?: string;
  }>(),
  { proseClass: "" }
);

const renderer = new marked.Renderer();

renderer.html = (token) => {
  if (typeof token === "string") {
    return escapeHtml(token);
  }

  return escapeHtml((token as { text?: string }).text ?? "");
};

const rendered = computed(() =>
  marked.parse(props.source, {
    gfm: true,
    breaks: true,
    renderer,
  }) as string
);
</script>

<template>
  <div class="md-prose" :class="props.proseClass" v-html="rendered"></div>
</template>