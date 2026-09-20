<script setup lang="ts">
import { computed } from "vue";
import { useAuthStore } from "../stores/auth";
import { highlightCode } from "../utils/highlight";

const auth = useAuthStore();

const SAMPLE_CODE = `"""
Pipeline that turns a repository into production-ready,
fully documented source code.
"""

from pathlib import Path


def load_source(path: Path) -> str:
    """Read a source file while tolerating broken encoding.

    Args:
        path: Absolute path to the file.

    Returns:
        The raw file contents as text.

    Raises:
        FileNotFoundError: When the file does not exist.
    """
    if not path.exists():
        raise FileNotFoundError(str(path))

    return path.read_text(encoding="utf-8", errors="ignore")`;

const highlighted = computed(() => highlightCode(SAMPLE_CODE, "python"));

const primaryCta = computed(() =>
  auth.isAuthenticated ? { name: "analyze" } : { name: "register" }
);

const FEATURES = [
  {
    title: "25+ languages supported",
    body: "Python, TypeScript, Go, Rust and more — each documented with its own idiomatic comment style.",
    icon: "M12 3l10 9-10 9-10-9 10-9z",
  },
  {
    title: "AST-validated output",
    body: "Every documented Python file is parsed before it is saved. Broken output never reaches your repo.",
    icon: "M12 3a9 9 0 1 0 9 9 9 9 0 0 0-9-9zm-1 13.5L6.5 12l1.4-1.4 3.1 3.1 5.6-5.6 1.4 1.4-7 7z",
  },
  {
    title: "Architecture analysis",
    body: "Beyond files: a repo-level report of execution flow, dependencies, APIs and improvements.",
    icon: "M4 5a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm16 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM5 7h6a4 4 0 0 1 4 4v2",
  },
  {
    title: "Shareable HTML docs",
    body: "Each file gets a clean static documentation page — signature, docstring and arguments at a glance.",
    icon: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
  },
  {
    title: "Background processing",
    body: "Reports run in the background with live status tracking. Close the tab, come back, read the result.",
    icon: "M12 8v4l2.5 2.5M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z",
  },
  {
    title: "Private & secure",
    body: "JWT-secured accounts, per-user report isolation and clean repo cleanup after every run.",
    icon: "M12 2l8 4v6c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6l8-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4z",
  },
];

const STEPS = [
  {
    number: "01",
    title: "Paste a repository URL",
    body: "DocGen shallow-clones the repo server-side and builds an interactive file tree for you.",
  },
  {
    number: "02",
    title: "Pick the files that matter",
    body: "Explore folders and tick the files you want documented. Select the whole repo if you like.",
  },
  {
    number: "03",
    title: "Get documented, production-ready code",
    body: "An AI engineer rewrites each file with docstrings, validates it, and writes an architecture report.",
  },
];
</script>

<template>
  <div>
    <!-- Hero -->
    <section class="relative overflow-hidden">
      <div
        class="pointer-events-none absolute top-0 right-0 h-72 w-72 translate-x-1/3 -translate-y-1/4 rounded-full bg-violet-500/20 blur-3xl"
      ></div>
      <div
        class="pointer-events-none absolute bottom-0 left-0 h-72 w-72 -translate-x-1/3 translate-y-1/4 rounded-full bg-cyan-500/15 blur-3xl"
      ></div>

      <div class="mx-auto grid max-w-7xl items-center gap-12 px-4 py-20 sm:px-6 lg:grid-cols-2 lg:py-28">
        <div class="animate-fade-up">
          <span
            class="chip mb-6 border-indigo-400/30 bg-indigo-500/10 text-indigo-300"
          >
            <span class="h-1.5 w-1.5 rounded-full bg-indigo-400"></span>
            AI-powered code documentation
          </span>

          <h1 class="text-4xl leading-tight font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Turn any repo into <span class="text-gradient">documented code</span>.
          </h1>

          <p class="mt-5 max-w-xl text-lg text-slate-400">
            DocGen reads your repository, rewrites each file with production-grade
            docstrings, validates it, and explains the whole architecture — in seconds.
          </p>

          <div class="mt-8 flex flex-wrap items-center gap-3">
            <router-link :to="primaryCta" class="btn-primary btn-lg">
              <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 5v14M5 12h14"></path>
              </svg>
              Start documenting
            </router-link>

            <router-link v-if="auth.isAuthenticated" :to="{ name: 'reports' }" class="btn-outline btn-lg">
              My reports
            </router-link>
            <router-link v-else :to="{ name: 'login' }" class="btn-outline btn-lg">
              Sign in
            </router-link>
          </div>

          <dl class="mt-12 grid max-w-md grid-cols-3 gap-6">
            <div>
              <dt class="text-2xl font-bold text-white">25+</dt>
              <dd class="mt-1 text-xs text-slate-500">languages</dd>
            </div>
            <div>
              <dt class="text-2xl font-bold text-white">3s</dt>
              <dd class="mt-1 text-xs text-slate-500">avg. per file</dd>
            </div>
            <div>
              <dt class="text-2xl font-bold text-white">100%</dt>
              <dd class="mt-1 text-xs text-slate-500">AST validated</dd>
            </div>
          </dl>
        </div>

        <!-- Code preview -->
        <div class="animate-float relative">
          <div class="card overflow-hidden shadow-2xl shadow-indigo-500/10">
            <div class="flex items-center gap-2 border-b border-white/10 bg-white/[0.03] px-4 py-3">
              <span class="h-3 w-3 rounded-full bg-rose-400/80"></span>
              <span class="h-3 w-3 rounded-full bg-amber-400/80"></span>
              <span class="h-3 w-3 rounded-full bg-emerald-400/80"></span>
              <span class="ml-3 font-mono text-xs text-slate-400">
                services/pipeline.py
              </span>
              <span
                class="ml-auto inline-flex items-center gap-1 rounded-full border border-emerald-400/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-300"
              >
                <span class="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-400"></span>
                documented
              </span>
            </div>

            <pre
              class="code-scroll overflow-x-auto p-5 text-[13px] leading-relaxed"
            ><code class="hljs language-python" v-html="highlighted"></code></pre>
          </div>
        </div>
      </div>
    </section>

    <!-- Features -->
    <section class="mx-auto max-w-7xl px-4 py-20 sm:px-6">
      <div class="mx-auto mb-14 max-w-2xl text-center">
        <p class="text-sm font-semibold tracking-wide text-indigo-400 uppercase">
          Features
        </p>
        <h2 class="section-title mt-3">
          Everything you need to ship <span class="text-gradient">readable code</span>
        </h2>
        <p class="mt-4 text-slate-400">
          Documentation that keeps up with your code — generated, validated and explained automatically.
        </p>
      </div>

      <div class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        <div
          v-for="feature in FEATURES"
          :key="feature.title"
          class="card card-hover group p-6"
        >
          <span
            class="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500/20 to-cyan-500/20 text-indigo-300 transition group-hover:text-cyan-300"
          >
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path :d="feature.icon"></path>
            </svg>
          </span>
          <h3 class="text-base font-semibold text-white">{{ feature.title }}</h3>
          <p class="mt-2 text-sm text-slate-400">{{ feature.body }}</p>
        </div>
      </div>
    </section>

    <!-- How it works -->
    <section class="border-y border-white/5 bg-ink-900/40 py-20">
      <div class="mx-auto max-w-7xl px-4 sm:px-6">
        <div class="mx-auto mb-14 max-w-2xl text-center">
          <p class="text-sm font-semibold tracking-wide text-indigo-400 uppercase">
            How it works
          </p>
          <h2 class="section-title mt-3">Three steps to clean code</h2>
        </div>

        <div class="grid gap-6 md:grid-cols-3">
          <div
            v-for="step in STEPS"
            :key="step.number"
            class="relative rounded-2xl border border-white/10 bg-white/[0.03] p-7"
          >
            <span
              class="bg-gradient-to-br from-indigo-400 to-cyan-400 bg-clip-text text-4xl font-extrabold text-transparent"
            >
              {{ step.number }}
            </span>
            <h3 class="mt-3 text-lg font-semibold text-white">{{ step.title }}</h3>
            <p class="mt-2 text-sm text-slate-400">{{ step.body }}</p>
          </div>
        </div>

        <div class="mt-16 text-center">
          <router-link :to="primaryCta" class="btn-primary btn-lg">
            Try it free — no credit card
          </router-link>
        </div>
      </div>
    </section>
  </div>
</template>