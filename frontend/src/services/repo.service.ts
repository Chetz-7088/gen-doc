import { http } from "./http";
import type { AxiosResponse } from "axios";
import type { RepoTree } from "../types";

export const repoService = {
  getTree(url: string) {
    return http.post<{ tree: RepoTree }, AxiosResponse<{ tree: RepoTree }>>(
      "/repo/tree",
      { url }
    );
  },
};