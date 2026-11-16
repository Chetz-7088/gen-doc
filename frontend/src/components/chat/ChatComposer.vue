<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";

const props = withDefaults(
  defineProps<{
    modelValue: string;
    busy?: boolean;
    disabled?: boolean;
    placeholder?: string;
  }>(),
  {
    busy: false,
    disabled: false,
    placeholder: "Ask about this repository…",
  }
);

const emit = defineEmits<{
  "update:modelValue": [value: string];
  send: [];
  stop: [];
}>();

const text = computed({
  get: () => props.modelValue,
  set: (value: string) => emit("update:modelValue", value),
});

const textarea = ref<HTMLTextAreaElement | null>(null);

const resize = () => {
  const element = textarea.value;

  if (!element) {
    return;
  }

  element.style.height = "auto";
  element.style.height = `${Math.min(element.scrollHeight, 200)}px`;
};

watch(
  () => props.modelValue,
  async () => {
    await nextTick();
    resize();
  }
);

onMounted(resize);

const keydown = (event: KeyboardEvent) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    emit("send");
  }
};
</script>

<template>
  <div class="border-t border-white/10 bg-ink-950/50 p-3 sm:p-4">
    <div
      class="flex items-end gap-2 rounded-2xl border border-white/10 bg-ink-800/70 p-2 transition focus-within:border-indigo-400/50"
    >
      <textarea
        ref="textarea"
        v-model="text"
        rows="1"
        class="max-h-[200px] min-h-[38px] flex-1 resize-none bg-transparent px-2 py-2 text-sm leading-relaxed text-slate-100 placeholder:text-slate-500 outline-none"
        :placeholder="placeholder"
        :disabled="disabled"
        @keydown="keydown"
      ></textarea>

      <button
        v-if="busy"
        class="btn-danger btn-sm shrink-0"
        type="button"
        @click="emit('stop')"
      >
        <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="currentColor">
          <rect x="6" y="6" width="12" height="12" rx="2"></rect>
        </svg>
        Stop
      </button>

      <button
        v-else
        class="btn-primary btn-sm shrink-0"
        type="button"
        :disabled="disabled || !text.trim()"
        @click="emit('send')"
      >
        Send
        <svg
          class="h-3.5 w-3.5"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M22 2L11 13"></path>
          <path d="M22 2l-7 20-4-9-9-4 20-7z"></path>
        </svg>
      </button>
    </div>

    <p class="mt-2 text-center text-[10px] text-slate-600">
      Enter to send · Shift+Enter for a new line · Answers cite repository files
    </p>
  </div>
</template>
