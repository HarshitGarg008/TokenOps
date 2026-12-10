import axios from "axios";
import type { TokenResponse } from "@/types/auth";

const api = axios.create({
  baseURL: "/api/v1",
  timeout: 60000,
  headers: {
    "Content-Type": "application/json",
  },
});

const refreshClient = axios.create({
  baseURL: "/api/v1",
  timeout: 15000,
});

let refreshPromise: Promise<string> | null = null;

export function saveTokens(tokens: TokenResponse) {
  sessionStorage.setItem("access_token", tokens.access_token);
  sessionStorage.setItem("refresh_token", tokens.refresh_token);
}

export function clearTokens() {
  sessionStorage.removeItem("access_token");
  sessionStorage.removeItem("refresh_token");
  sessionStorage.removeItem("organization_id");
}

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("access_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

async function refreshAccessToken(): Promise<string> {
  const refreshToken = sessionStorage.getItem("refresh_token");

  if (!refreshToken) {
    throw new Error("No refresh token available");
  }

  const { data } = await refreshClient.post<TokenResponse>(
    "/auth/refresh",
    { refresh_token: refreshToken }
  );

  // Prevent an old refresh request from restoring a logged-out session.
  if (sessionStorage.getItem("refresh_token") !== refreshToken) {
    throw new Error("Session changed");
  }

  saveTokens(data);

  return data.access_token;
}

api.interceptors.response.use(
  (response) => response,

  async (error) => {
    const originalRequest = error.config;

    if (
      !originalRequest ||
      error.response?.status !== 401 ||
      originalRequest._retry ||
      originalRequest.url?.startsWith("/auth/login") ||
      originalRequest.url?.startsWith("/auth/register") ||
      originalRequest.url?.startsWith("/auth/refresh") ||
      originalRequest.url?.startsWith("/gateway/")
    ) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      const currentToken = sessionStorage.getItem("access_token");
      const sentToken = originalRequest.headers?.Authorization;

      // Another request may have already refreshed the token.
      if (currentToken && sentToken !== `Bearer ${currentToken}`) {
        originalRequest.headers.Authorization = `Bearer ${currentToken}`;
        return api(originalRequest);
      }

      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null;
        });
      }

      const accessToken = await refreshPromise;

      originalRequest.headers.Authorization = `Bearer ${accessToken}`;

      return api(originalRequest);
    } catch (refreshError) {
      clearTokens();

      window.dispatchEvent(new Event("tokenops:session-expired"));

      return Promise.reject(refreshError);
    }
  }
);

export default api;