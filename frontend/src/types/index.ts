export interface AuthResponse {
  message: string;
  token: string;
}

export interface RepoTreeNode {
  _type: "file" | "folder";
  children: Record<string, RepoTreeNode>;
}

export type RepoTree = Record<string, RepoTreeNode>;

export type ReportStatus = "queued" | "processing" | "analyzing" | "completed" | "failed";

export interface ReportProgress {
  total: number;
  completed: number;
  current_file: string | null;
}

export interface ReportSourceFile {
  path: string;
  content: string;
}

export interface DocumentedFile {
  path: string;
  status: "completed" | "failed";
  source_path?: string;
  html_path?: string;
  content?: string;
  error?: string;
}

export type AiLogStatus = "started" | "success" | "error";

export interface AiLogEntry {
  _log_id: string;
  timestamp: string;
  phase: string;
  detail: string;
  model: string;
  status: AiLogStatus;
  estimated_tokens: number | null;
  actual_tokens: number | null;
  prompt: string;
  response: string | null;
  error: string | null;
}

export interface Report {
  _id: string;
  user_id: string;
  repo_url: string;
  selected_files: string[];
  status: ReportStatus;
  file_summaries: DocumentedFile[];
  final_analysis: string;
  chunk_analysis?: string[];
  files: ReportSourceFile[];
  created_at: string;
  completed_at: string | null;
  progress?: ReportProgress;
  analysis_status?: "pending" | "running" | "completed" | "failed";
  analysis_error?: string | null;
  ai_log?: AiLogEntry[];
  chat_repository_id?: string | null;
}

export interface CreateReportResponse {
  report_id: string;
}

export interface ApiError {
  detail?: string;
}

// ---------------------------------------------------------------------------
// Code chat / RAG
// ---------------------------------------------------------------------------

export type RepositoryStatus = "queued" | "indexing" | "ready" | "failed";

export interface IndexProgress {
  files_total: number;
  chunks_total: number;
  chunks_done: number;
  current_file: string | null;
}

export interface IndexedRepository {
  _id: string;
  user_id: string;
  url: string;
  name: string;
  status: RepositoryStatus;
  commit_hash: string | null;
  file_count: number;
  chunk_count: number;
  progress?: IndexProgress;
  embedding_model: string;
  error: string | null;
  created_at: string;
  indexed_at: string | null;
}

export interface ChatCitation {
  path: string;
  language?: string;
  start_line: number;
  end_line: number;
  score: number;
  snippet: string;
}

export type ChatRole = "user" | "assistant";

export interface ChatMessage {
  _id: string;
  chat_id: string;
  role: ChatRole;
  content: string;
  citations: ChatCitation[];
  created_at: string;
  error?: string | null;
}

export interface ChatSession {
  _id: string;
  user_id: string;
  repository_id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatDetail {
  chat: ChatSession;
  messages: ChatMessage[];
}

export interface RepoFile {
  path: string;
  language: string;
  size_bytes: number;
  content: string;
}

export interface RepoSearchMatch {
  start_line: number;
  end_line: number;
  score: number;
  snippet: string;
}

export interface RepoSearchResult {
  path: string;
  language: string;
  score: number;
  matches: RepoSearchMatch[];
  content?: string | null;
}

export interface RepoSearchResponse {
  query: string;
  results: RepoSearchResult[];
}