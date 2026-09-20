import { defineStore } from "pinia";

export type ToastType = "success" | "error" | "info";

export interface ToastItem {
  id: number;
  type: ToastType;
  message: string;
}

export const useToastStore = defineStore("toast", {
  state: () => ({
    toasts: [] as ToastItem[],
    nextId: 0,
  }),

  actions: {
    push(type: ToastType, message: string, duration = 4000) {
      const id = ++this.nextId;

      this.toasts.push({ id, type, message });

      setTimeout(() => this.dismiss(id), duration);
    },

    success(message: string) {
      this.push("success", message);
    },

    error(message: string) {
      this.push("error", message);
    },

    info(message: string) {
      this.push("info", message);
    },

    dismiss(id: number) {
      this.toasts = this.toasts.filter((toast) => toast.id !== id);
    },
  },
});