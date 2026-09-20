import { http } from "./http";
import type { AxiosResponse } from "axios";
import type { CreateReportResponse, Report } from "../types";

export const reportService = {
  create(url: string, paths: string[]) {
    return http.post<CreateReportResponse, AxiosResponse<CreateReportResponse>>(
      "/reports/create",
      { url, paths }
    );
  },

  list() {
    return http.get<Report[], AxiosResponse<Report[]>>("/reports");
  },

  get(id: string) {
    return http.get<Report, AxiosResponse<Report>>(`/reports/${id}`);
  },

  remove(id: string) {
    return http.delete<{ message: string }, AxiosResponse<{ message: string }>>(
      `/reports/${id}`
    );
  },
};