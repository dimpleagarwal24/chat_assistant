export interface ChatRequest {
  user_id: string;
  message: string;
}

export interface ChatResponse {
  reply: string;
  matched_products: string[];
  requires_more_info: boolean;
  missing_fields: string[];
}

export type Role = "user" | "assistant" | "system";

export interface ChatMessage {
  id: string;
  role: Role;
  content: string;
  /** Raw API response captured for assistant turns — powers the debug panel. */
  raw?: ChatResponse;
  /** Free-text error if the request failed. */
  error?: string;
  ts: number;
}
