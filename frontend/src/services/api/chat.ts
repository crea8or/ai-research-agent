import { authenticatedFetch } from "./authenticatedFetch";

const API_URL = import.meta.env.VITE_API_BASE_URL;

export interface ChatResponse {
  conversation_id: number;
  response: string;
}

export async function sendMessage(
  message: string,
  token: string,
  refreshAccessToken: () => Promise<string | null>,
  conversationId?: number,
): Promise<ChatResponse> {
  const response = await authenticatedFetch(
    token,
    refreshAccessToken,
    (currentToken) =>
      fetch(`${API_URL}/ai/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${currentToken}`,
        },
        body: JSON.stringify({
          message,
          conversation_id: conversationId ?? null,
        }),
      }),
  );

  if (!response.ok) {
    throw new Error("Unable to generate response");
  }

  return response.json();
}