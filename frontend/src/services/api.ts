import axios from "axios";

// const API = axios.create({
//   baseURL: import.meta.env.VITE_API_URL
// });
const API = axios.create({
  baseURL: import.meta.env.VITE_LOCAL_API_URL
});

API.interceptors.request.use(config => {

  const token =
    localStorage.getItem("token");

  if (token) {

    config.headers.Authorization =
      `Bearer ${token}`;
  }

  return config;
});

export const getRepoTree = (
  url: string
) =>
  API.post("/repo/tree", { url });

export const getFiles = (
  url: string,
  paths: string[]
) =>
  API.post("/repo/files", {
    url,
    paths
  });

export const analyzeRepo = (
  url: string,
  paths: string[]
) =>
  API.post("/repo/analyze", {
    url,
    paths
  });

export const registerUser = (
  name: string,
  email: string,
  password: string
) =>
  API.post("/auth/register", {
    name,
    email,
    password
  });

export const loginUser = (
  email: string,
  password: string
) =>
  API.post("/auth/login", {
    email,
    password
  });

export const createReport = (
  url: string,
  paths: string[]
) =>
  API.post("/reports/create", {
    url,
    paths
  });

export const getReports = () =>
  API.get("/reports");

export const getReport = (
  reportId: string
) =>
  API.get(`/reports/${reportId}`);

export const deleteReport = (
  reportId: string
) =>
  API.delete(`/reports/${reportId}`);

export default API;