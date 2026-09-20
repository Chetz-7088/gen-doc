<script setup lang="ts">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { useToastStore } from "../stores/toast";
import { extractError } from "../services/http";

const auth = useAuthStore();
const toast = useToastStore();
const router = useRouter();
const route = useRoute();

const email = ref("");
const password = ref("");
const loading = ref(false);
const error = ref("");

const submit = async () => {
  if (loading.value) {
    return;
  }

  error.value = "";

  if (!email.value || !password.value) {
    error.value = "Please fill in all fields.";
    return;
  }

  loading.value = true;

  try {
    await auth.login(email.value.trim(), password.value);

    toast.success("Welcome back!");

    const redirect =
      typeof route.query.redirect === "string"
        ? route.query.redirect
        : "/analyze";

    await router.push(redirect);
  } catch (err) {
    error.value = extractError(err, "Login failed");
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <div class="mx-auto flex max-w-md flex-col px-4 py-16 sm:py-24">
    <div class="mb-8 text-center">
      <span
        class="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/25"
      >
        <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M16 18l6-6-6-6"></path>
          <path d="M8 6l-6 6 6 6"></path>
        </svg>
      </span>
      <h1 class="text-3xl font-bold text-white">Welcome back</h1>
      <p class="mt-2 text-sm text-slate-400">
        Sign in to document your repositories.
      </p>
    </div>

    <form class="card animate-scale-in p-8" @submit.prevent="submit">
      <label class="mb-1.5 block text-sm font-medium text-slate-300">
        Email
      </label>
      <input
        v-model="email"
        type="email"
        placeholder="you@example.com"
        class="input mb-5"
        autocomplete="email"
      />

      <label class="mb-1.5 block text-sm font-medium text-slate-300">
        Password
      </label>
      <input
        v-model="password"
        type="password"
        placeholder="••••••••"
        class="input mb-5"
        autocomplete="current-password"
      />

      <div
        v-if="error"
        class="mb-4 rounded-xl border border-rose-400/25 bg-rose-500/10 px-4 py-3 text-sm text-rose-300"
      >
        {{ error }}
      </div>

      <button type="submit" class="btn-primary btn-lg w-full" :disabled="loading">
        <svg
          v-if="loading"
          class="h-4 w-4 animate-spin"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="3"
        >
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor"></circle>
          <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-linecap="round"></path>
        </svg>
        {{ loading ? "Signing in..." : "Sign in" }}
      </button>
    </form>

    <p class="mt-6 text-center text-sm text-slate-400">
      New to DocGen?
      <router-link :to="{ name: 'register' }" class="font-semibold text-indigo-400 hover:text-indigo-300">
        Create an account
      </router-link>
    </p>
  </div>
</template>