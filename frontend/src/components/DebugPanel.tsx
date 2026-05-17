import { useState } from "react";
import type { ChatResponse } from "../types";

interface Props {
  data: ChatResponse;
}

export function DebugPanel({ data }: Props) {
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-1.5 text-xs text-slate-500">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-1 rounded hover:text-slate-700"
        aria-expanded={open}
      >
        <span
          className={`inline-block transition-transform ${open ? "rotate-90" : ""}`}
        >
          ▸
        </span>
        Debug
        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
          {data.matched_products.length} matched
          {data.requires_more_info ? " · needs info" : ""}
        </span>
      </button>
      {open && (
        <div className="mt-2 space-y-2 rounded-md border border-slate-200 bg-slate-50 p-2.5">
          <KV label="matched_products" value={JSON.stringify(data.matched_products)} />
          <KV
            label="requires_more_info"
            value={String(data.requires_more_info)}
          />
          <KV label="missing_fields" value={JSON.stringify(data.missing_fields)} />
          <div>
            <div className="mb-1 font-medium text-slate-600">raw response</div>
            <pre className="max-h-64 overflow-auto rounded bg-slate-900 p-2 text-[11px] leading-snug text-emerald-200">
{JSON.stringify(data, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}

function KV({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-wrap items-baseline gap-2">
      <span className="font-mono text-[11px] text-slate-500">{label}</span>
      <code className="rounded bg-white px-1.5 py-0.5 text-[11px] text-slate-800 ring-1 ring-slate-200">
        {value}
      </code>
    </div>
  );
}
