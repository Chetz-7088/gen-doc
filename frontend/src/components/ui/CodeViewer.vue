<script setup lang="ts">
import { computed, ref } from "vue";
import { getLanguageName, highlightCode, languageForPath } from "../../utils/highlight";
import { fileName } from "../../utils/format";

const props = withDefaults(
  defineProps<{
    code?: string;
    path?: string;
    showHeader?: boolean;
  }>(),
  { code: "", path: "", showHeader: true }
);

const copied = ref(false);

const language = computed(() => languageForPath(props.path));

const highlighted = computed(() => {
  if (!props.code) {
    return "";
  }

  return highlightCode(props.code, language.value);
});

const headerPath = computed(() => props.path || getLanguageName(language.value));

const headerName = computed(() => fileName(props.path) || getLanguageName(language.value));

const copyCode = async () => {
  if (!props.code) {
    return;
  }

  try {
    await navigator.clipboard.writeText(props.code);
    copied.value = true;
    setTimeout(() => {
      copied.value = false;
    }, 1800);
  } catch {
    /* clipboard unavailable */
  }
};
</script>

<template>
  <div class="overflow-hidden rounded-xl border border-white/10 bg-ink-950">
    <div
      v-if="showHeader"
      class="flex items-center justify-between gap-3 border-b border-white/10 bg-white/[0.03] px-4 py-2.5"
    >
      <div class="flex min-w-0 items-center gap-2">
        <span class="h-2.5 w-2.5 shrink-0 rounded-full bg-indigo-400/70"></span>
        <span class="min-w-0 flex-1 flex-col">
          <span class="block truncate text-xs font-semibold text-slate-200">
            {{ headerName }}
          </span>
          <span class="block truncate font-mono text-[10px] text-slate-500">
            {{ headerPath }}
          </span>
        </span>
      </div>

      <div class="flex shrink-0 items-center gap-1">
        <slot name="actions" />

        <button
          class="shrink-0 rounded-lg px-2 py-1 text-xs font-medium text-slate-400 transition hover:bg-white/10 hover:text-white"
          @click="copyCode"
        >
          {{ copied ? "Copied ✓" : "Copy" }}
        </button>
      </div>
    </div>

    <pre
      v-if="code"
      class="code-scroll max-h-[70vh] overflow-auto p-4 text-[13px] leading-relaxed"
    ><code class="hljs language-{{ language || 'text' }}" v-html="highlighted"></code></pre>

    <div v-else class="flex items-center justify-center px-4 py-12 text-sm text-slate-500">
      No content to display.
    </div>
  </div>
</template>