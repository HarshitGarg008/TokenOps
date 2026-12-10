import axios from "axios";

import type {
  ChatRequest,
  ChatResponse,
} from "@/types/gateway";

const gatewayApi = axios.create({
  baseURL: "/api/v1",
  timeout: 120000,

  headers: {
    "Content-Type": "application/json",
  },
});

export const gatewayService = {
  async chat(
    request: ChatRequest,
    apiKey: string,
    signal?: AbortSignal
  ): Promise<ChatResponse> {
    const { data } = await gatewayApi.post<ChatResponse>(
      "/gateway/chat",
      request,
      {
        headers: {
          "X-API-Key": apiKey,
        },
        signal,
      }
    );

    return data;
  },
};