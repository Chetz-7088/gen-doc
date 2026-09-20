<script setup lang="ts">
import SiteNav from "./components/layout/SiteNav.vue";
import ToastContainer from "./components/ui/ToastContainer.vue";
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <SiteNav />

    <main class="flex-1">
      <router-view />
    </main>

    <footer class="border-t border-white/5 py-6">
      <p class="text-center text-xs text-slate-600">
        DocGen · AI-powered repository documentation
      </p>
    </footer>

    <ToastContainer />
  </div>
</template>