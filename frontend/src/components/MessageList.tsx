import { useEffect, useRef } from "react";
import type { ChatMessage } from "../types";
import { MessageBubble } from "./MessageBubble";
import { TypingIndicator } from "./TypingIndicator";

interface Props {
  messages: ChatMessage[];
  sending: boolean;
}

const SUGGESTIONS = [
  "Which card suits me if I travel a lot?",
  "Am I eligible for a personal loan?",
  "Compare the travel card and the cashback card.",
  "What's the annual fee on the travel credit card?",
];

export function MessageList({ messages, sending }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, sending]);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center px-6 py-12 text-center">
        <div className="mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-600 text-xl font-bold">
          $
        </div>
        <h1 className="text-xl font-semibold text-slate-900">
          How can I help with your finances?
        </h1>
        <p className="mt-1 max-w-md text-sm text-slate-500">
          I can answer questions about the Travel Credit Card, Cashback Credit Card,
          and Personal Loan — including eligibility, fees, and benefits.
        </p>
        <div className="mt-6 grid w-full max-w-xl grid-cols-1 gap-2 sm:grid-cols-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              data-suggestion={s}
              className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-sm text-slate-700 shadow-sm hover:border-brand-300 hover:bg-brand-50"
              onClick={() => {
                // Dispatch a custom event so the composer can pick it up.
                window.dispatchEvent(
                  new CustomEvent<string>("sfa:suggestion", { detail: s })
                );
              }}
            >
              {s}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col gap-3 px-4 py-6">
      {messages.map((m) => (
        <MessageBubble key={m.id} message={m} />
      ))}
      {sending && <TypingIndicator />}
      <div ref={bottomRef} />
    </div>
  );
}
