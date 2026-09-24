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
}

export interface CreateReportResponse {
  report_id: string;
}

export interface ApiError {
  detail?: string;
}