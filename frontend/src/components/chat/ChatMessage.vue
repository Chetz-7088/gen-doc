<script setup lang="ts">
import type { ChatMessage as ChatMessageType, ChatCitation } from "../../types";
import MarkdownView from "../ui/MarkdownView.vue";
import CitationList from "./CitationList.vue";

withDefaults(
  defineProps<{
    message: ChatMessageType;
    streaming?: boolean;
  }>(),
  { streaming: false }
);

const emit = defineEmits<{
  citation: [citation: ChatCitation];
}>();
</script>

<template>
  <div v-if="message.role === 'user'" class="flex justify-end">
    <div
      class="max-w-[88%] rounded-2xl rounded-br-md bg-gradient-to-br from-indigo-500 to-violet-500 px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap text-white shadow-lg shadow-indigo-500/15 sm:max-w-[75%]"
    >
      {{ message.content }}
    </div>
  </div>

  <div v-else class="flex gap-3">
    <span
      class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-indigo-400/25 bg-indigo-500/10 text-indigo-300"
    >
      <svg
        class="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z"></path>
        <path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z"></path>
      </svg>
    </span>

    <div class="min-w-0 flex-1">
      <div
        v-if="message.content"
        class="rounded-2xl rounded-tl-md border border-white/10 bg-white/[0.03] px-4 py-3"
      >
        <MarkdownView :source="message.content" />
        <span
          v-if="streaming"
          class="mt-1 inline-block h-3.5 w-1.5 animate-pulse rounded-full bg-indigo-300 align-middle"
        ></span>
      </div>

      <div v-else-if="streaming" class="flex items-center gap-1.5 px-1 py-2">
        <span class="h-1.5 w-1.5 animate-bounce rounded-full bg-indigo-300 [animation-delay:-0.3s]"></span>
        <span class="h-1.5 w-1.5 animate-bounce rounded-full bg-indigo-300 [animation-delay:-0.15s]"></span>
        <span class="h-1.5 w-1.5 animate-bounce rounded-full bg-indigo-300"></span>
      </div>

      <CitationList
        v-if="message.citations.length"
        :citations="message.citations"
        @select="emit('citation', $event)"
      />

      <p
        v-if="message.error"
        class="mt-2 rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
      >
        {{ message.error }}
      </p>
    </div>
  </div>
</template>
