import { useEffect, useRef, useState } from "react";

interface Props {
  onSend: (text: string) => void;
  disabled?: boolean;
}

export function Composer({ onSend, disabled }: Props) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const handler = (e: Event) => {
      const detail = (e as CustomEvent<string>).detail;
      if (typeof detail === "string") {
        setValue(detail);
        textareaRef.current?.focus();
      }
    };
    window.addEventListener("sfa:suggestion", handler as EventListener);
    return () => window.removeEventListener("sfa:suggestion", handler as EventListener);
  }, []);

  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 200) + "px";
  }, [value]);

  function submit() {
    const v = value.trim();
    if (!v || disabled) return;
    onSend(v);
    setValue("");
  }

  return (
    <div className="sticky bottom-0 border-t border-slate-200 bg-white/95 backdrop-blur">
      <form
        className="mx-auto flex max-w-3xl items-end gap-2 px-4 py-3"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          rows={1}
          placeholder="Ask about cards, loans, eligibility… (Enter to send, Shift+Enter for newline)"
          disabled={disabled}
          className="flex-1 resize-none rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm leading-relaxed text-slate-900 shadow-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100 disabled:bg-slate-100 disabled:text-slate-400"
        />
        <button
          type="submit"
          disabled={disabled || !value.trim()}
          className="inline-flex h-10 items-center gap-1.5 rounded-xl bg-brand-600 px-4 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {disabled ? "…" : "Send"}
        </button>
      </form>
      <p className="mx-auto max-w-3xl px-4 pb-2 text-[11px] text-slate-400">
        Replies are grounded in the product catalogue. The assistant won't answer
        questions outside Travel Card, Cashback Card, or Personal Loan.
      </p>
    </div>
  );
}
