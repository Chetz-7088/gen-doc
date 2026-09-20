<script setup lang="ts">
import { ref, watch } from "vue";

const props = defineProps<{
  checked: boolean;
  indeterminate?: boolean;
}>();

const emit = defineEmits<{
  (e: "change", checked: boolean): void;
}>();

const checkbox = ref<HTMLInputElement | null>(null);

watch(
  () => [props.checked, props.indeterminate] as const,
  () => {
    if (checkbox.value) {
      checkbox.value.indeterminate = Boolean(props.indeterminate);
    }
  },
  { flush: "post" }
);

const onChange = (event: Event) => {
  emit("change", (event.target as HTMLInputElement).checked);
};
</script>

<template>
  <input
    ref="checkbox"
    type="checkbox"
    :checked="props.checked"
    class="h-4 w-4 cursor-pointer rounded border-white/30 bg-ink-950 accent-indigo-500 focus:ring-indigo-400/40"
    @change="onChange"
  />
</template>