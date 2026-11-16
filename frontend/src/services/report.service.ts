import { http } from "./http";
import type { AxiosResponse } from "axios";
import type { CreateReportResponse, Report } from "../types";

export const reportService = {
  create(url: string, paths: string[], indexForChat = false) {
    return http.post<CreateReportResponse, AxiosResponse<CreateReportResponse>>(
      "/reports/create",
      { url, paths, index_for_chat: indexForChat }
    );
  },

  list() {
    return http.get<Report[], AxiosResponse<Report[]>>("/reports");
  },

  get(id: string) {
    return http.get<Report, AxiosResponse<Report>>(`/reports/${id}`);
  },

  analyze(id: string) {
    return http.post<
      { message: string; report_id: string },
      AxiosResponse<{ message: string; report_id: string }>
    >(`/reports/${id}/analyze`);
  },

  remove(id: string) {
    return http.delete<{ message: string }, AxiosResponse<{ message: string }>>(
      `/reports/${id}`
    );
  },
};