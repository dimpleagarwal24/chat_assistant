import { useCallback, useEffect, useRef, useState } from "react";
import {
  MESSAGES_STORAGE_KEY_PREFIX,
  USER_ID_STORAGE_KEY,
} from "../utils/constants";
import { generateUserId, newId } from "../utils/id";
import { sendChat, ApiError, resetUser as apiResetUser } from "../services/api";
import type { ChatMessage } from "../types";

function loadUserId(): string {
  const existing = localStorage.getItem(USER_ID_STORAGE_KEY);
  if (existing && existing.trim()) return existing;
  const fresh = generateUserId();
  localStorage.setItem(USER_ID_STORAGE_KEY, fresh);
  return fresh;
}

function loadMessages(userId: string): ChatMessage[] {
  try {
    const raw = localStorage.getItem(MESSAGES_STORAGE_KEY_PREFIX + userId);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as ChatMessage[]) : [];
  } catch {
    return [];
  }
}

function saveMessages(userId: string, messages: ChatMessage[]) {
  try {
    localStorage.setItem(
      MESSAGES_STORAGE_KEY_PREFIX + userId,
      JSON.stringify(messages.slice(-200))
    );
  } catch {
    /* quota — ignore */
  }
}

export interface UseChatResult {
  userId: string;
  messages: ChatMessage[];
  sending: boolean;
  error: string | null;
  send: (text: string) => Promise<void>;
  resetSession: () => Promise<void>;
  switchUser: (newUserId?: string) => Promise<void>;
}

export function useChat(): UseChatResult {
  const [userId, setUserId] = useState<string>(() => loadUserId());
  const [messages, setMessages] = useState<ChatMessage[]>(() => loadMessages(loadUserId()));
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    saveMessages(userId, messages);
  }, [userId, messages]);

  const send = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || sending) return;
      setError(null);

      const userMsg: ChatMessage = {
        id: newId(),
        role: "user",
        content: trimmed,
        ts: Date.now(),
      };
      setMessages((m) => [...m, userMsg]);
      setSending(true);

      const ac = new AbortController();
      abortRef.current = ac;

      try {
        const res = await sendChat({ user_id: userId, message: trimmed }, ac.signal);
        const assistantMsg: ChatMessage = {
          id: newId(),
          role: "assistant",
          content: res.reply,
          raw: res,
          ts: Date.now(),
        };
        setMessages((m) => [...m, assistantMsg]);
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        const detail =
          err instanceof ApiError
            ? `${err.message} (status ${err.status})`
            : (err as Error).message || "Network error";
        setError(detail);
        const assistantMsg: ChatMessage = {
          id: newId(),
          role: "assistant",
          content: `Sorry — I couldn't reach the assistant. ${detail}`,
          error: detail,
          ts: Date.now(),
        };
        setMessages((m) => [...m, assistantMsg]);
      } finally {
        setSending(false);
        abortRef.current = null;
      }
    },
    [sending, userId]
  );

  const resetSession = useCallback(async () => {
    abortRef.current?.abort();
    try {
      await apiResetUser(userId);
    } catch {
      /* network errors are non-fatal for a reset */
    }
    setMessages([]);
    setError(null);
    localStorage.removeItem(MESSAGES_STORAGE_KEY_PREFIX + userId);
  }, [userId]);

  const switchUser = useCallback(
    async (next?: string) => {
      abortRef.current?.abort();
      const proposed = (next ?? "").trim() || generateUserId();
      localStorage.setItem(USER_ID_STORAGE_KEY, proposed);
      setUserId(proposed);
      setMessages(loadMessages(proposed));
      setError(null);
    },
    []
  );

  return { userId, messages, sending, error, send, resetSession, switchUser };
}
