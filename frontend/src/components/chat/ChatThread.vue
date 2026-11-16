<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { ChatCitation, ChatMessage } from "../../types";
import ChatMessageView from "./ChatMessage.vue";

const props = withDefaults(
  defineProps<{
    messages: ChatMessage[];
    streaming?: boolean;
    loading?: boolean;
    repoName?: string;
  }>(),
  {
    streaming: false,
    loading: false,
    repoName: "",
  }
);

const emit = defineEmits<{
  citation: [citation: ChatCitation];
  suggest: [text: string];
}>();

const bottom = ref<HTMLElement | null>(null);

const signature = computed(() =>
  props.messages
    .map((message) => `${message._id}:${message.content.length}:${message.citations.length}`)
    .join("|")
);

watch(signature, async () => {
  await nextTick();
  bottom.value?.scrollIntoView({ block: "end" });
});

const SUGGESTIONS = [
  "Show me the authentication code.",
  "Where is the database connection configured?",
  "Summarise the main entry point.",
  "How are the API routes organised?",
];
</script>

<template>
  <div class="flex h-full flex-col">
    <div
      v-if="loading"
      class="flex flex-1 items-center justify-center px-6 py-16 text-sm text-slate-500"
    >
      Loading conversation…
    </div>

    <div
      v-else-if="messages.length === 0"
      class="flex flex-1 flex-col items-center justify-center px-6 py-12 text-center"
    >
      <span
        class="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-indigo-400/20 bg-indigo-500/10 text-indigo-300"
      >
        <svg
          class="h-7 w-7"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M21 11.5a8.4 8.4 0 0 1-8.5 8.5 8.6 8.6 0 0 1-3.8-.9L3 21l1.9-5.7A8.5 8.5 0 1 1 21 11.5z"></path>
        </svg>
      </span>

      <h2 class="text-xl font-semibold text-white">
        Ask {{ repoName || "this repository" }}
      </h2>
      <p class="mt-2 max-w-md text-sm text-slate-400">
        Search the indexed code semantically. Answers include clickable file and
        line citations, and you can open the full source behind any citation.
      </p>

      <div class="mt-7 grid w-full max-w-xl gap-2 sm:grid-cols-2">
        <button
          v-for="suggestion in SUGGESTIONS"
          :key="suggestion"
          class="rounded-xl border border-white/10 bg-white/[0.03] px-3.5 py-3 text-left text-xs text-slate-300 transition hover:border-indigo-400/40 hover:bg-indigo-500/10 hover:text-white"
          @click="emit('suggest', suggestion)"
        >
          {{ suggestion }}
        </button>
      </div>
    </div>

    <div v-else class="mx-auto w-full max-w-3xl space-y-6 px-4 py-6 sm:px-6">
      <ChatMessageView
        v-for="(message, index) in messages"
        :key="message._id"
        :message="message"
        :streaming="
          streaming && index === messages.length - 1 && message.role === 'assistant'
        "
        @citation="emit('citation', $event)"
      />

      <div ref="bottom"></div>
    </div>
  </div>
</template>
