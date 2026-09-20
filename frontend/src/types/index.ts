export interface AuthResponse {
  message: string;
  token: string;
}

export interface RepoTreeNode {
  _type: "file" | "folder";
  children: Record<string, RepoTreeNode>;
}

export type RepoTree = Record<string, RepoTreeNode>;

export type ReportStatus = "queued" | "processing" | "completed" | "failed";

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

export interface Report {
  _id: string;
  user_id: string;
  repo_url: string;
  selected_files: string[];
  status: ReportStatus;
  file_summaries: DocumentedFile[];
  final_analysis: string;
  files: ReportSourceFile[];
  created_at: string;
  completed_at: string | null;
}

export interface CreateReportResponse {
  report_id: string;
}

export interface ApiError {
  detail?: string;
}