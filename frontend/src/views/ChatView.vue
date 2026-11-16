<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import type {
  ChatCitation,
  ChatMessage,
  ChatSession,
  IndexedRepository,
} from "../types";
import { chatService } from "../services/chat.service";
import { extractError } from "../services/http";
import { useToastStore } from "../stores/toast";
import { usePolling } from "../composables/usePolling";
import { repoDisplayName } from "../utils/format";
import RepoPicker from "../components/chat/RepoPicker.vue";
import ChatThread from "../components/chat/ChatThread.vue";
import ChatComposer from "../components/chat/ChatComposer.vue";
import IndexProgress from "../components/chat/IndexProgress.vue";
import FileSnippetDrawer from "../components/chat/FileSnippetDrawer.vue";

interface DrawerState {
  path: string;
  content: string;
  language: string;
  startLine: number;
  endLine: number;
  loading: boolean;
  error: string;
}

const route = useRoute();
const router = useRouter();
const toast = useToastStore();

const repos = ref<IndexedRepository[]>([]);
const sessions = ref<ChatSession[]>([]);
const activeRepo = ref<IndexedRepository | null>(null);
const activeSession = ref<ChatSession | null>(null);
const messages = ref<ChatMessage[]>([]);

const loadingRepos = ref(true);
const loadingSession = ref(false);
const adding = ref(false);
const creating = ref(false);
const streaming = ref(false);
const url = ref("");
const draft = ref("");
const pickerError = ref("");
const error = ref("");

const drawer = ref<DrawerState | null>(null);

let controller: AbortController | null = null;

const canChat = computed(() => activeRepo.value?.status === "ready");

const statusChipClass = computed(() => {
  switch (activeRepo.value?.status) {
    case "ready":
      return "border-emerald-400/25 bg-emerald-500/10 text-emerald-300";
    case "failed":
      return "border-rose-400/25 bg-rose-500/10 text-rose-300";
    case "indexing":
      return "border-amber-400/25 bg-amber-500/10 text-amber-300";
    default:
      return "border-slate-400/20 bg-slate-500/10 text-slate-300";
  }
});

const upsertRepo = (repo: IndexedRepository) => {
  const index = repos.value.findIndex((item) => item._id === repo._id);

  if (index === -1) {
    repos.value.unshift(repo);
  } else {
    repos.value[index] = repo;
  }
};

const poll = usePolling(async () => {
  const repo = activeRepo.value;

  if (!repo) {
    return true;
  }

  try {
    const { data } = await chatService.getRepository(repo._id);

    activeRepo.value = data;
    upsertRepo(data);

    return data.status !== "queued" && data.status !== "indexing";
  } catch {
    return true;
  }
}, 2500);

const maybeStartPolling = (repo: IndexedRepository | null) => {
  if (repo && (repo.status === "queued" || repo.status === "indexing")) {
    poll.start();
  }
};

const loadRepos = async () => {
  loadingRepos.value = true;

  try {
    const { data } = await chatService.listRepositories();
    repos.value = data;
  } catch (err) {
    pickerError.value = extractError(err, "Could not load repositories.");
  } finally {
    loadingRepos.value = false;
  }
};

const loadSessions = async (repositoryId: string) => {
  try {
    const { data } = await chatService.listSessions(repositoryId);
    sessions.value = data;
  } catch {
    sessions.value = [];
  }
};

const selectRepo = async (repo: IndexedRepository, updateRoute = true) => {
  activeRepo.value = repo;
  activeSession.value = null;
  messages.value = [];
  error.value = "";
  url.value = repo.url;

  await loadSessions(repo._id);
  maybeStartPolling(repo);

  if (updateRoute) {
    void router.replace({ name: "chat", query: { repo: repo._id } });
  }
};

const openSession = async (sessionId: string) => {
  loadingSession.value = true;
  error.value = "";

  try {
    const { data } = await chatService.getSession(sessionId);

    activeSession.value = data.chat;
    messages.value = data.messages;

    let repo =
      repos.value.find((item) => item._id === data.chat.repository_id) ?? null;

    if (!repo) {
      try {
        const response = await chatService.getRepository(data.chat.repository_id);
        repo = response.data;
        upsertRepo(repo);
      } catch {
        repo = null;
      }
    }

    if (repo) {
      activeRepo.value = repo;
      url.value = repo.url;
      await loadSessions(repo._id);
      maybeStartPolling(repo);
    }
  } catch (err) {
    error.value = extractError(err, "Could not load this chat.");
  } finally {
    loadingSession.value = false;
  }
};

const addRepository = async () => {
  const target = url.value.trim();

  if (!target || adding.value) {
    return;
  }

  adding.value = true;
  pickerError.value = "";

  try {
    const { data } = await chatService.createRepository(target);

    upsertRepo(data.repository);
    await selectRepo(data.repository);
    maybeStartPolling(data.repository);

    if (data.started) {
      toast.success("Indexing started — this can take a few minutes.");
    }
  } catch (err) {
    pickerError.value = extractError(err, "Could not index this repository.");
  } finally {
    adding.value = false;
  }
};

const reindex = async (repo: IndexedRepository) => {
  try {
    const { data } = await chatService.reindexRepository(repo._id);

    upsertRepo(data.repository);

    if (activeRepo.value?._id === repo._id) {
      activeRepo.value = data.repository;
    }

    maybeStartPolling(data.repository);
    toast.success("Re-indexing started.");
  } catch (err) {
    toast.error(extractError(err, "Could not re-index this repository."));
  }
};

const removeRepo = async (repo: IndexedRepository) => {
  if (
    !window.confirm(
      `Remove the index for ${repo.name}? Its chats will be deleted too.`
    )
  ) {
    return;
  }

  try {
    await chatService.deleteRepository(repo._id);

    repos.value = repos.value.filter((item) => item._id !== repo._id);

    if (activeRepo.value?._id === repo._id) {
      activeRepo.value = null;
      activeSession.value = null;
      messages.value = [];
      sessions.value = [];
    }

    toast.success("Repository index removed.");
  } catch (err) {
    toast.error(extractError(err, "Could not remove this repository."));
  }
};

const newChat = async () => {
  const repo = activeRepo.value;

  if (!repo || repo.status !== "ready" || creating.value) {
    return;
  }

  creating.value = true;

  try {
    const { data } = await chatService.createSession(repo._id);

    activeSession.value = data;
    messages.value = [];
    await loadSessions(repo._id);

    void router.replace({
      name: "chat",
      params: { id: data._id },
      query: { repo: repo._id },
    });
  } catch (err) {
    toast.error(extractError(err, "Could not start a chat."));
  } finally {
    creating.value = false;
  }
};

const removeSession = async (session: ChatSession) => {
  if (!window.confirm(`Delete "${session.title}"?`)) {
    return;
  }

  try {
    await chatService.deleteSession(session._id);

    if (activeSession.value?._id === session._id) {
      activeSession.value = null;
      messages.value = [];
      void router.replace({
        name: "chat",
        query: activeRepo.value ? { repo: activeRepo.value._id } : undefined,
      });
    }

    if (activeRepo.value) {
      await loadSessions(activeRepo.value._id);
    }
  } catch (err) {
    toast.error(extractError(err, "Could not delete this chat."));
  }
};

const sendMessage = async (rawContent: string) => {
  const content = rawContent.trim();
  const repo = activeRepo.value;

  if (!content || streaming.value || !repo || repo.status !== "ready") {
    return;
  }

  error.value = "";

  let session = activeSession.value;

  if (!session) {
    try {
      const { data } = await chatService.createSession(repo._id);
      session = data;
      activeSession.value = data;
      await loadSessions(repo._id);
    } catch (err) {
      error.value = extractError(err, "Could not start a chat.");
      return;
    }
  }

  const chatId = session._id;
  const now = new Date().toISOString();

  const userMessage: ChatMessage = {
    _id: `local-user-${Date.now()}`,
    chat_id: chatId,
    role: "user",
    content,
    citations: [],
    created_at: now,
  };

  const assistantMessage: ChatMessage = {
    _id: `local-assistant-${Date.now()}`,
    chat_id: chatId,
    role: "assistant",
    content: "",
    citations: [],
    created_at: now,
  };

  messages.value = [...messages.value, userMessage, assistantMessage];

  const assistantIndex = messages.value.length - 1;

  streaming.value = true;
  controller = new AbortController();

  const updateAssistant = (update: (message: ChatMessage) => void) => {
    const current = messages.value[assistantIndex];

    if (current) {
      update(current);
    }
  };

  try {
    await chatService.streamMessage(
      chatId,
      content,
      {
        onToken(token) {
          updateAssistant((message) => {
            message.content += token;
          });
        },
        onCitations(citations) {
          updateAssistant((message) => {
            message.citations = citations;
          });
        },
        onError(detail) {
          error.value = detail;
          updateAssistant((message) => {
            message.error = detail;
          });
        },
        onDone(payload) {
          updateAssistant((message) => {
            Object.assign(message, payload.message);
          });

          if (payload.chat) {
            activeSession.value = payload.chat;
          }
        },
      },
      controller.signal
    );
  } catch (err) {
    if ((err as Error).name !== "AbortError") {
      const message = extractError(err, "Could not get an answer.");
      error.value = message;
      updateAssistant((current) => {
        current.error = message;
      });
    }
  } finally {
    streaming.value = false;
    controller = null;

    await loadSessions(repo._id);

    if (activeSession.value) {
      const match = sessions.value.find(
        (item) => item._id === activeSession.value?._id
      );

      if (match) {
        activeSession.value = match;
      }
    }
  }
};

const submit = () => {
  const content = draft.value.trim();

  if (!content) {
    return;
  }

  draft.value = "";
  void sendMessage(content);
};

const suggest = (text: string) => {
  if (streaming.value) {
    return;
  }

  void sendMessage(text);
};

const stop = () => {
  controller?.abort();
};

const openCitation = async (citation: ChatCitation) => {
  const repo = activeRepo.value;

  if (!repo) {
    return;
  }

  drawer.value = {
    path: citation.path,
    content: citation.snippet,
    language: citation.language ?? "",
    startLine: citation.start_line,
    endLine: citation.end_line,
    loading: true,
    error: "",
  };

  try {
    const { data } = await chatService.getFile(repo._id, citation.path);

    drawer.value = {
      path: data.path,
      content: data.content,
      language: data.language,
      startLine: citation.start_line,
      endLine: citation.end_line,
      loading: false,
      error: "",
    };
  } catch {
    drawer.value = {
      path: citation.path,
      content: citation.snippet,
      language: citation.language ?? "",
      startLine: citation.start_line,
      endLine: citation.end_line,
      loading: false,
      error: "Could not load the full file — showing the cited snippet.",
    };
  }
};

const closeDrawer = () => {
  drawer.value = null;
};

onMounted(async () => {
  await loadRepos();

  const repoQuery =
    typeof route.query.repo === "string" ? route.query.repo : undefined;
  const urlQuery =
    typeof route.query.url === "string" ? route.query.url : undefined;
  const sessionId =
    typeof route.params.id === "string" ? route.params.id : undefined;

  if (urlQuery) {
    url.value = urlQuery;
  }

  if (sessionId) {
    await openSession(sessionId);
    return;
  }

  if (repoQuery) {
    let repo = repos.value.find((item) => item._id === repoQuery) ?? null;

    if (!repo) {
      try {
        const { data } = await chatService.getRepository(repoQuery);
        repo = data;
        upsertRepo(repo);
      } catch {
        repo = null;
      }
    }

    if (repo) {
      await selectRepo(repo, false);
    }
  }
});

watch(
  () => route.params.id,
  (value) => {
    const sessionId = typeof value === "string" ? value : undefined;

    if (sessionId && sessionId !== activeSession.value?._id) {
      void openSession(sessionId);
    }
  }
);

watch(
  () => route.query.repo,
  (value) => {
    const repoId = typeof value === "string" ? value : undefined;

    if (!repoId || repoId === activeRepo.value?._id) {
      return;
    }

    const repo = repos.value.find((item) => item._id === repoId);

    if (repo) {
      void selectRepo(repo, false);
    }
  }
);

onBeforeUnmount(() => {
  controller?.abort();
});
</script>

<template>
  <div
    class="mx-auto flex w-full max-w-7xl flex-col gap-4 px-4 py-6 sm:px-6 lg:h-[calc(100vh-4rem)] lg:flex-row"
  >
    <aside class="card flex min-h-[20rem] w-full shrink-0 flex-col overflow-hidden lg:w-80">
      <RepoPicker
        v-model:url="url"
        :repos="repos"
        :active-id="activeRepo?._id ?? null"
        :loading="loadingRepos"
        :adding="adding"
        :error="pickerError"
        @select="selectRepo"
        @submit="addRepository"
        @reindex="reindex"
        @remove="removeRepo"
      />

      <div class="border-t border-white/10 px-4 py-3">
        <div class="flex items-center justify-between">
          <h2 class="text-xs font-semibold tracking-wide text-slate-400 uppercase">
            Chats
          </h2>
          <button
            class="btn-ghost btn-sm"
            :disabled="!canChat || creating"
            @click="newChat"
          >
            <svg
              class="h-3.5 w-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M12 5v14M5 12h14"></path>
            </svg>
            New
          </button>
        </div>
      </div>

      <div class="min-h-0 flex-1 overflow-y-auto p-2">
        <p v-if="!activeRepo" class="px-2.5 py-3 text-xs text-slate-500">
          Select a repository to see its conversations.
        </p>

        <p
          v-else-if="sessions.length === 0"
          class="px-2.5 py-3 text-xs text-slate-500"
        >
          No chats yet. Ask a question to start one.
        </p>

        <div
          v-for="session in sessions"
          :key="session._id"
          class="group mb-1 flex cursor-pointer items-center gap-2 rounded-lg px-2.5 py-2 transition"
          :class="
            session._id === activeSession?._id
              ? 'bg-indigo-500/15 ring-1 ring-indigo-400/20'
              : 'hover:bg-white/5'
          "
          @click="openSession(session._id)"
        >
          <svg
            class="h-3.5 w-3.5 shrink-0 text-slate-500"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M21 11.5a8.4 8.4 0 0 1-8.5 8.5 8.6 8.6 0 0 1-3.8-.9L3 21l1.9-5.7A8.5 8.5 0 1 1 21 11.5z"></path>
          </svg>

          <div class="min-w-0 flex-1">
            <p class="truncate text-xs font-medium text-slate-200">
              {{ session.title }}
            </p>
            <p class="text-[10px] text-slate-500">
              {{ session.message_count }} messages
            </p>
          </div>

          <button
            class="shrink-0 rounded-md p-1 text-slate-600 opacity-0 transition group-hover:opacity-100 hover:bg-rose-500/10 hover:text-rose-300"
            title="Delete chat"
            @click.stop="removeSession(session)"
          >
            <svg
              class="h-3.5 w-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M3 6h18M8 6V4h8v2m1 0l-1 14H8L7 6m3 5v6m4-6v6"></path>
            </svg>
          </button>
        </div>
      </div>
    </aside>

    <section class="card flex min-h-[60vh] flex-1 flex-col overflow-hidden">
      <template v-if="activeRepo">
        <header
          class="flex shrink-0 items-center justify-between gap-3 border-b border-white/10 px-4 py-3"
        >
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2">
              <p class="truncate text-sm font-semibold text-white">
                {{ activeRepo.name }}
              </p>
              <span class="chip" :class="statusChipClass">
                {{ activeRepo.status }}
              </span>
            </div>
            <p class="mt-0.5 truncate font-mono text-[10px] text-slate-500">
              {{ activeRepo.url }}
              <span v-if="activeRepo.commit_hash">
                · {{ activeRepo.commit_hash.slice(0, 7) }}
              </span>
            </p>
          </div>

          <button
            class="btn-outline btn-sm shrink-0"
            :disabled="!canChat || creating"
            @click="newChat"
          >
            New chat
          </button>
        </header>

        <div v-if="activeRepo.status !== 'ready'" class="flex flex-1 flex-col items-center justify-center p-8 text-center">
          <div class="w-full max-w-md rounded-2xl border border-white/10 bg-white/[0.02] p-6">
            <IndexProgress :repo="activeRepo" />
            <p v-if="activeRepo.status === 'failed'" class="mt-4 text-sm text-rose-300">
              {{ activeRepo.error || "Indexing failed. You can retry from the repository list." }}
            </p>
            <p v-else class="mt-4 text-sm text-slate-400">
              This repository is being indexed. You can start chatting as soon as it is ready.
            </p>
          </div>
        </div>

        <template v-else>
          <div class="min-h-0 flex-1 overflow-y-auto">
            <ChatThread
              :messages="messages"
              :loading="loadingSession"
              :streaming="streaming"
              :repo-name="repoDisplayName(activeRepo.url)"
              @citation="openCitation"
              @suggest="suggest"
            />
          </div>

          <div
            v-if="error"
            class="border-t border-rose-400/20 bg-rose-500/10 px-4 py-2 text-xs text-rose-300"
          >
            {{ error }}
          </div>

          <ChatComposer
            v-model="draft"
            :busy="streaming"
            :disabled="!canChat"
            @send="submit"
            @stop="stop"
          />
        </template>
      </template>

      <div v-else class="flex flex-1 flex-col items-center justify-center px-6 py-16 text-center">
        <span class="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/5 text-slate-400">
          <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 11.5a8.4 8.4 0 0 1-8.5 8.5 8.6 8.6 0 0 1-3.8-.9L3 21l1.9-5.7A8.5 8.5 0 1 1 21 11.5z"></path>
          </svg>
        </span>
        <h2 class="text-xl font-semibold text-white">Code Chat</h2>
        <p class="mt-2 max-w-md text-sm text-slate-400">
          Index a public repository to ask questions about its codebase, find
          authentication logic, and get answers with file citations.
        </p>
      </div>
    </section>

    <FileSnippetDrawer
      v-if="drawer"
      :open="!!drawer"
      :path="drawer.path"
      :content="drawer.content"
      :language="drawer.language"
      :start-line="drawer.startLine"
      :end-line="drawer.endLine"
      :loading="drawer.loading"
      :error="drawer.error"
      @close="closeDrawer"
    />
  </div>
</template>
