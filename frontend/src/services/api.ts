import { API_BASE_URL } from "../utils/constants";
import type { ChatRequest, ChatResponse } from "../types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function sendChat(req: ChatRequest, signal?: AbortSignal): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
    signal,
  });
  const text = await res.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    /* leave as text */
  }
  if (!res.ok) {
    const detail =
      (data as { detail?: string } | null)?.detail ?? text ?? `HTTP ${res.status}`;
    throw new ApiError(detail, res.status);
  }
  return data as ChatResponse;
}

export async function resetUser(userId: string): Promise<void> {
  await fetch(`${API_BASE_URL}/reset/${encodeURIComponent(userId)}`, {
    method: "POST",
  });
}

export async function pingHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE_URL}/health`);
    return res.ok;
  } catch {
    return false;
  }
}
