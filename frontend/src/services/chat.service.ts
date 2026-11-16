import type { AxiosResponse } from "axios";
import type {
  ChatCitation,
  ChatDetail,
  ChatMessage,
  ChatSession,
  IndexedRepository,
  RepoFile,
  RepoSearchResponse,
} from "../types";
import { API_BASE_URL, http } from "./http";
import { readSse } from "../utils/sse";

export interface RepositoryIndexResponse {
  repository: IndexedRepository;
  started: boolean;
}

export interface ChatAnswerResponse {
  user_message: ChatMessage;
  message: ChatMessage;
  citations: ChatCitation[];
  chat: ChatSession;
}

export interface StreamDonePayload {
  message: ChatMessage;
  chat_id: string;
  chat: ChatSession;
}

export interface StreamHandlers {
  onToken?: (text: string) => void;
  onCitations?: (citations: ChatCitation[]) => void;
  onDone?: (payload: StreamDonePayload) => void;
  onError?: (detail: string) => void;
}

const streamBaseUrl = API_BASE_URL.replace(/\/+$/, "");

export const chatService = {
  createRepository(url: string) {
    return http.post<
      RepositoryIndexResponse,
      AxiosResponse<RepositoryIndexResponse>
    >("/chat/repositories", { url });
  },

  listRepositories() {
    return http.get<IndexedRepository[], AxiosResponse<IndexedRepository[]>>(
      "/chat/repositories"
    );
  },

  getRepository(id: string) {
    return http.get<IndexedRepository, AxiosResponse<IndexedRepository>>(
      `/chat/repositories/${id}`
    );
  },

  reindexRepository(id: string) {
    return http.post<
      RepositoryIndexResponse,
      AxiosResponse<RepositoryIndexResponse>
    >(`/chat/repositories/${id}/reindex`);
  },

  deleteRepository(id: string) {
    return http.delete<{ message: string }, AxiosResponse<{ message: string }>>(
      `/chat/repositories/${id}`
    );
  },

  getFile(id: string, path: string) {
    return http.get<RepoFile, AxiosResponse<RepoFile>>(
      `/chat/repositories/${id}/files`,
      { params: { path } }
    );
  },

  search(id: string, query: string, limit = 8, includeContent = false) {
    return http.post<RepoSearchResponse, AxiosResponse<RepoSearchResponse>>(
      `/chat/repositories/${id}/search`,
      { query, limit, include_content: includeContent }
    );
  },

  createSession(repositoryId: string, title?: string) {
    return http.post<ChatSession, AxiosResponse<ChatSession>>("/chat/sessions", {
      repository_id: repositoryId,
      title,
    });
  },

  listSessions(repositoryId?: string) {
    return http.get<ChatSession[], AxiosResponse<ChatSession[]>>("/chat/sessions", {
      params: repositoryId ? { repository_id: repositoryId } : undefined,
    });
  },

  getSession(id: string) {
    return http.get<ChatDetail, AxiosResponse<ChatDetail>>(`/chat/sessions/${id}`);
  },

  deleteSession(id: string) {
    return http.delete<{ message: string }, AxiosResponse<{ message: string }>>(
      `/chat/sessions/${id}`
    );
  },

  sendMessage(id: string, content: string) {
    return http.post<ChatAnswerResponse, AxiosResponse<ChatAnswerResponse>>(
      `/chat/sessions/${id}/messages`,
      { content }
    );
  },

  async streamMessage(
    id: string,
    content: string,
    handlers: StreamHandlers,
    signal?: AbortSignal
  ): Promise<void> {
    const token = localStorage.getItem("token");

    const response = await fetch(
      `${streamBaseUrl}/chat/sessions/${id}/messages/stream`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ content }),
        signal,
      }
    );

    if (response.status === 401) {
      localStorage.removeItem("token");

      if (window.location.pathname !== "/login") {
        window.location.assign("/login");
      }

      throw new Error("Your session expired. Please sign in again.");
    }

    if (!response.ok) {
      let detail = `Request failed (${response.status}).`;

      try {
        const data = (await response.json()) as { detail?: string };

        if (data.detail) {
          detail = data.detail;
        }
      } catch {
        // Keep the status-based message.
      }

      throw new Error(detail);
    }

    await readSse(response, (event, data) => {
      if (event === "token") {
        handlers.onToken?.(String((data as { text?: string }).text ?? ""));
        return;
      }

      if (event === "citations") {
        const citations = (data as { citations?: ChatCitation[] }).citations;
        handlers.onCitations?.(Array.isArray(citations) ? citations : []);
        return;
      }

      if (event === "done") {
        handlers.onDone?.(data as StreamDonePayload);
        return;
      }

      if (event === "error") {
        handlers.onError?.(String((data as { detail?: string }).detail ?? "Chat failed."));
      }
    });
  },
};
