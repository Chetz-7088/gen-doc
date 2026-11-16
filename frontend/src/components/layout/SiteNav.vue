<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "../../stores/auth";

const auth = useAuthStore();
const route = useRoute();
const router = useRouter();

const isAuthenticated = computed(() => auth.isAuthenticated);

const links = [
  { name: "analyze", label: "Analyze" },
  { name: "reports", label: "My Reports" },
  { name: "chat", label: "Code Chat" },
];

const handleLogout = () => {
  auth.logout();
  void router.push({ name: "login" });
};
</script>

<template>
  <header class="sticky top-0 z-40 border-b border-white/5 bg-ink-950/80 backdrop-blur-xl">
    <div class="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
      <router-link :to="{ name: 'home' }" class="flex items-center gap-2.5">
        <span
          class="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/25"
        >
          <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M16 18l6-6-6-6" />
            <path d="M8 6l-6 6 6 6" />
          </svg>
        </span>
        <span class="text-lg font-bold tracking-tight text-white">
          Doc<span class="text-gradient">Gen</span>
        </span>
      </router-link>

      <nav class="hidden items-center gap-6 sm:flex">
        <router-link
          v-for="link in links"
          :key="link.name"
          :to="{ name: link.name }"
          class="text-sm font-medium text-slate-400 transition hover:text-white"
          :class="{ 'text-white': route.name === link.name }"
        >
          {{ link.label }}
        </router-link>
      </nav>

      <div class="flex items-center gap-3">
        <template v-if="isAuthenticated">
          <span
            class="hidden items-center gap-2 rounded-full border border-white/10 bg-white/5 py-1 pr-3 pl-1 text-sm font-medium text-slate-300 md:flex"
          >
            <span
              class="flex h-6 w-6 items-center justify-center rounded-full bg-gradient-to-br from-cyan-400 to-indigo-500 text-xs font-bold text-white"
            >
              {{ (auth.user?.email || "?").charAt(0).toUpperCase() }}
            </span>
            <span class="max-w-[10rem] truncate">{{ auth.user?.email }}</span>
          </span>

          <button class="btn-ghost btn-md" @click="handleLogout">
            Logout
          </button>
        </template>

        <template v-else>
          <router-link :to="{ name: 'login' }" class="btn-ghost btn-md hidden sm:inline-flex">
            Sign in
          </router-link>
          <router-link :to="{ name: 'register' }" class="btn-primary btn-md">
            Get started
          </router-link>
        </template>
      </div>
    </div>
  </header>
</template>