import { defineStore } from "pinia";
import { decodeJwt } from "../utils/jwt";
import { authService } from "../services/auth.service";

export interface AuthUser {
  id: string;
  email: string;
}

export const useAuthStore = defineStore("auth", {
  state: () => ({
    token: localStorage.getItem("token"),
  }),

  getters: {
    isAuthenticated: (state) => Boolean(state.token),

    user(state): AuthUser | null {
      if (!state.token) {
        return null;
      }

      const payload = decodeJwt(state.token);

      if (!payload?.id) {
        return null;
      }

      return {
        id: String(payload.id),
        email: String(payload.email ?? ""),
      };
    },
  },

  actions: {
    setToken(token: string) {
      this.token = token;
      localStorage.setItem("token", token);
    },

    async login(email: string, password: string) {
      const { data } = await authService.login(email, password);
      this.setToken(data.token);
    },

    async register(name: string, email: string, password: string) {
      const { data } = await authService.register(name, email, password);
      this.setToken(data.token);
    },

    logout() {
      this.token = null;
      localStorage.removeItem("token");
    },
  },
});