import { useState } from "react";

interface Props {
  userId: string;
  onSwitchUser: (next?: string) => void | Promise<void>;
  onReset: () => void | Promise<void>;
  backendOnline: boolean | null;
}

export function Header({ userId, onSwitchUser, onReset, backendOnline }: Props) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(userId);

  function commit() {
    setEditing(false);
    if (draft.trim() && draft.trim() !== userId) {
      onSwitchUser(draft.trim());
    } else {
      setDraft(userId);
    }
  }

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-lg bg-brand-600 text-white font-bold">
            $
          </div>
          <div>
            <div className="text-sm font-semibold leading-tight">
              Smart Financial Assistant
            </div>
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <span
                className={`inline-block h-1.5 w-1.5 rounded-full ${
                  backendOnline === null
                    ? "bg-slate-300"
                    : backendOnline
                    ? "bg-emerald-500"
                    : "bg-red-500"
                }`}
              />
              {backendOnline === null
                ? "checking…"
                : backendOnline
                ? "backend online"
                : "backend offline"}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div className="hidden text-xs text-slate-500 sm:block">user</div>
          {editing ? (
            <input
              autoFocus
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onBlur={commit}
              onKeyDown={(e) => {
                if (e.key === "Enter") commit();
                if (e.key === "Escape") {
                  setDraft(userId);
                  setEditing(false);
                }
              }}
              className="w-40 rounded-md border border-slate-300 px-2 py-1 text-xs focus:border-brand-500 focus:outline-none"
            />
          ) : (
            <button
              onClick={() => {
                setDraft(userId);
                setEditing(true);
              }}
              className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 font-mono text-xs text-slate-700 hover:bg-slate-100"
              title="Click to rename / switch user"
            >
              {userId}
            </button>
          )}
          <button
            onClick={() => onSwitchUser()}
            className="rounded-md border border-slate-200 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
            title="Generate a brand-new user"
          >
            New user
          </button>
          <button
            onClick={() => onReset()}
            className="rounded-md border border-red-200 bg-red-50 px-2 py-1 text-xs text-red-700 hover:bg-red-100"
            title="Clear this user's memory and chat"
          >
            Reset
          </button>
        </div>
      </div>
    </header>
  );
}
