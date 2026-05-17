/**
 * Local-storage persistence layer for chat sessions. Kept separate from the
 * React hook so it can be unit-tested or swapped for a different backend.
 */
import {
  MESSAGES_STORAGE_KEY_PREFIX,
  USER_ID_STORAGE_KEY,
} from "../utils/constants";
import type { ChatMessage } from "../types";

export const chatStore = {
  getUserId(): string | null {
    return localStorage.getItem(USER_ID_STORAGE_KEY);
  },
  setUserId(id: string): void {
    localStorage.setItem(USER_ID_STORAGE_KEY, id);
  },
  clearUserId(): void {
    localStorage.removeItem(USER_ID_STORAGE_KEY);
  },
  getMessages(userId: string): ChatMessage[] {
    try {
      const raw = localStorage.getItem(MESSAGES_STORAGE_KEY_PREFIX + userId);
      return raw ? (JSON.parse(raw) as ChatMessage[]) : [];
    } catch {
      return [];
    }
  },
  setMessages(userId: string, messages: ChatMessage[]): void {
    try {
      localStorage.setItem(
        MESSAGES_STORAGE_KEY_PREFIX + userId,
        JSON.stringify(messages.slice(-200))
      );
    } catch {
      /* quota — ignore */
    }
  },
  clearMessages(userId: string): void {
    localStorage.removeItem(MESSAGES_STORAGE_KEY_PREFIX + userId);
  },
};
