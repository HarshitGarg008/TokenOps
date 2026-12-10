import api from "./api";

import type {
  User,
  LoginRequest,
  RegisterRequest,
  RegisterResponse,
  TokenResponse,
  Organization,
} from "@/types/auth";

export const authService = {
  async login(request: LoginRequest) {
    const { data } = await api.post<TokenResponse>(
      "/auth/login",
      request
    );

    return data;
  },

  async register(request: RegisterRequest) {
    const { data } = await api.post<RegisterResponse>(
      "/auth/register",
      request
    );

    return data;
  },

  async getCurrentUser() {
    const { data } = await api.get<User>("/auth/me");

    return data;
  },

  async getOrganizations() {
    const { data } = await api.get<Organization[]>(
      "/organizations"
    );

    return data;
  },

  async logout() {
    await api.post("/auth/logout");
  },
};