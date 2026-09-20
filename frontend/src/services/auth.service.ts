import { http } from "./http";
import type { AxiosResponse } from "axios";
import type { AuthResponse } from "../types";

export const authService = {
  register(name: string, email: string, password: string) {
    return http.post<AuthResponse, AxiosResponse<AuthResponse>>("/auth/register", {
      name,
      email,
      password,
    });
  },

  login(email: string, password: string) {
    return http.post<AuthResponse, AxiosResponse<AuthResponse>>("/auth/login", {
      email,
      password,
    });
  },
};