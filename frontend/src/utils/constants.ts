export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://localhost:8000";

export const USER_ID_STORAGE_KEY = "sfa.userId";
export const MESSAGES_STORAGE_KEY_PREFIX = "sfa.messages.";
