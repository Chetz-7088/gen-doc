<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import CodeViewer from "../ui/CodeViewer.vue";

const props = withDefaults(
  defineProps<{
    open: boolean;
    path: string;
    content: string;
    language?: string;
    startLine?: number;
    endLine?: number;
    loading?: boolean;
    error?: string;
  }>(),
  {
    language: "",
    startLine: 0,
    endLine: 0,
    loading: false,
    error: "",
  }
);

const emit = defineEmits<{
  close: [];
}>();

const showFull = ref(false);

watch(
  () => props.path,
  () => {
    showFull.value = false;
  }
);

const displayed = computed(() => {
  if (!props.content || showFull.value) {
    return props.content;
  }

  const lines = props.content.split("\n");
  const start = Math.max(0, (props.startLine || 1) - 1 - 8);
  const end = Math.min(
    lines.length,
    (props.endLine || props.startLine || 1) + 8
  );

  return lines.slice(start, end).join("\n");
});

const rangeLabel = computed(() => {
  if (showFull.value) {
    return "Full file";
  }

  if (props.startLine > 0) {
    return `Lines ${props.startLine}–${props.endLine || props.startLine}`;
  }

  return "";
});

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === "Escape" && props.open) {
    emit("close");
  }
};

onMounted(() => window.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => window.removeEventListener("keydown", onKeydown));
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm"
      @click.self="emit('close')"
    >
      <aside
        class="flex h-full w-full max-w-3xl flex-col border-l border-white/10 bg-ink-950 shadow-2xl"
      >
        <header class="flex items-start justify-between gap-4 border-b border-white/10 px-5 py-4">
          <div class="min-w-0">
            <p class="text-xs font-semibold tracking-wide text-slate-400 uppercase">
              Citation
            </p>
            <p class="mt-1 truncate font-mono text-sm text-slate-200" :title="path">
              {{ path }}
            </p>
            <p class="mt-0.5 text-xs text-indigo-300">{{ rangeLabel }}</p>
          </div>

          <div class="flex shrink-0 items-center gap-2">
            <button
              v-if="content"
              class="btn-ghost btn-sm"
              @click="showFull = !showFull"
            >
              {{ showFull ? "Cited range" : "Full file" }}
            </button>

            <button
              class="btn-ghost btn-sm"
              title="Close"
              @click="emit('close')"
            >
              <svg
                class="h-4 w-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M18 6L6 18M6 6l12 12"></path>
              </svg>
            </button>
          </div>
        </header>

        <div class="flex-1 overflow-y-auto p-4 sm:p-5">
          <p
            v-if="loading"
            class="flex items-center gap-2 px-1 py-6 text-sm text-slate-400"
          >
            <span class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-300/30 border-t-indigo-300"></span>
            Loading source file…
          </p>

          <p
            v-else-if="error"
            class="rounded-xl border border-amber-400/20 bg-amber-500/10 px-4 py-3 text-xs text-amber-200"
          >
            {{ error }}
          </p>

          <CodeViewer
            v-if="!loading && content"
            :code="displayed"
            :path="path"
          />

          <p
            v-else-if="!loading"
            class="px-1 py-6 text-sm text-slate-500"
          >
            This file is no longer available in the index.
          </p>
        </div>
      </aside>
    </div>
  </Teleport>
</template>
