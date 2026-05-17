import { useEffect, useState } from "react";
import { Composer } from "./components/Composer";
import { Header } from "./components/Header";
import { MessageList } from "./components/MessageList";
import { useChat } from "./hooks/useChat";
import { pingHealth } from "./services/api";

export default function App() {
  const { userId, messages, sending, error, send, resetSession, switchUser } = useChat();
  const [online, setOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let alive = true;
    pingHealth().then((ok) => alive && setOnline(ok));
    const id = setInterval(async () => {
      const ok = await pingHealth();
      if (alive) setOnline(ok);
    }, 15000);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);

  return (
    <div className="flex h-full flex-col">
      <Header
        userId={userId}
        onSwitchUser={switchUser}
        onReset={resetSession}
        backendOnline={online}
      />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col">
        <MessageList messages={messages} sending={sending} />
      </main>
      {error && (
        <div className="mx-auto w-full max-w-3xl px-4">
          <div className="mb-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </div>
        </div>
      )}
      <Composer onSend={send} disabled={sending} />
    </div>
  );
}
