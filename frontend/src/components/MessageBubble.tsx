import ReactMarkdown from "react-markdown";
import type { ChatMessage } from "../types";
import { DebugPanel } from "./DebugPanel";

interface Props {
  message: ChatMessage;
}

export function MessageBubble({ message }: Props) {
  const isUser = message.role === "user";
  return (
    <div
      className={`flex w-full animate-fade-in ${
        isUser ? "justify-end" : "justify-start"
      }`}
    >
      <div
        className={`max-w-[85%] sm:max-w-[75%] ${
          isUser ? "items-end" : "items-start"
        } flex flex-col`}
      >
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm leading-relaxed shadow-sm ${
            isUser
              ? "rounded-br-md bg-brand-600 text-white"
              : message.error
              ? "rounded-bl-md border border-red-200 bg-red-50 text-red-900"
              : "rounded-bl-md border border-slate-200 bg-white text-slate-900"
          }`}
        >
          {isUser ? (
            <span className="whitespace-pre-wrap break-words">{message.content}</span>
          ) : (
            <div className="md break-words">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>
        {!isUser && message.raw && <DebugPanel data={message.raw} />}
      </div>
    </div>
  );
}
