import axios from "axios";

const API = axios.create({
  baseURL: "http://127.0.0.1:8000"
});

export const getRepoTree = (url: string) =>
  API.post("/repo/tree", { url });

export const getFiles = (url: string, paths: string[]) =>
  API.post("/repo/files", { url, paths });

export const analyzeRepo = (url: string, paths: string[]) =>
  API.post("/repo/analyze", { url, paths });