import { useEffect, useRef, useState } from "react";
import { useAuth } from "../auth/authContext";
import { streamChat } from "../../services/api/streamChat";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export function ChatPage() {
  const { accessToken } = useAuth();
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<number>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const messagesContainer = messagesContainerRef.current;
    messagesContainer?.scrollTo({
      top: messagesContainer.scrollHeight,
      behavior: "smooth",
    });
  }, [loading, messages]);

  async function handleSend() {
    const message = input.trim();

    if (!message || loading || !accessToken) return;

    const controller = new AbortController();
    controllerRef.current = controller;

    setInput("");
    setError(null);
    setLoading(true);

    setMessages((previous) => [
      ...previous,
      { role: "user", content: message },
      { role: "assistant", content: "" },
    ]);

    try {
      await streamChat({
        message,
        accessToken,
        conversationId,
        signal: controller.signal,

        onToken: (content) => {
          setMessages((previous) => {
            const updated = [...previous];
            const last = updated[updated.length - 1];

            updated[updated.length - 1] = {
              ...last,
              content: last.content + content,
            };

            return updated;
          });
        },

        onDone: (data) => {
          setConversationId(data.conversation_id);
        },
      });
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err instanceof Error ? err.message : "AI generation failed");
      }
    } finally {
      controllerRef.current = null;
      setLoading(false);
    }
  }
  /* 
  return (
    <div className="mx-auto flex h-[calc(100vh-9rem)] max-w-4xl flex-col">
      <h1 className="mb-4 text-2xl font-bold">AI Research Assistant</h1>

      <div
        ref={messagesContainerRef}
        className="flex-1 space-y-4 overflow-y-auto rounded-xl border bg-white p-5"
      >
        {messages.map((message, index) => (
          <div
            key={index}
            className={`max-w-[85%] rounded-xl p-3 ${
              message.role === "user"
                ? "ml-auto bg-blue-600 text-white"
                : "bg-slate-100 text-slate-900"
            }`}
          >
            {message.content}
          </div>
        ))}

        {loading && <p className="text-sm text-slate-500">AI is thinking...</p>}

        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}
      </div>

      <div className="mt-4 flex gap-2">
        <textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();
              void handleSend();
            }
          }}
          placeholder="Ask something..."
          className="flex-1 resize-none rounded-lg border p-3"
          rows={2}
        />

        <button
          onClick={handleSend}
          disabled={loading || !input.trim() || !accessToken}
          className="rounded-lg bg-blue-600 px-5 text-white disabled:opacity-50"
        >
          Send
        </button>
      </div>

      {!accessToken && (
        <p className="mt-2 text-xs text-amber-700">
          Sign in to start a conversation.
        </p>
      )}
    </div>
  );
 */
  return (
    <div className="mx-auto flex h-[calc(100vh-9rem)] max-w-4xl flex-col">
      <h1 className="mb-4 text-2xl font-bold">AI Research Assistant</h1>

      <div
        ref={messagesContainerRef}
        className="flex-1 space-y-4 overflow-y-auto rounded-xl border p-5"
      >
        {messages.map((message, index) => (
          <div
            key={index}
            className={
              message.role === "user"
                ? "ml-auto max-w-[85%] rounded-xl bg-blue-600 p-3 text-white"
                : "max-w-[85%] rounded-xl bg-slate-100 p-3"
            }
          >
            {message.content ||
              (loading && message.role === "assistant" ? "Thinking..." : "")}
          </div>
        ))}
      </div>

      {error && (
        <p role="alert" className="mt-2 text-red-600">
          {error}
        </p>
      )}

      <div className="mt-4 flex gap-2">
        <textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();
              void handleSend();
            }
          }}
          placeholder="Ask something..."
          className="flex-1 resize-none rounded-lg border p-3"
          rows={2}
          disabled={loading}
        />

        <button
          onClick={handleSend}
          disabled={loading || !input.trim() || !accessToken}
          className="rounded-lg bg-blue-600 px-5 text-white disabled:opacity-50"
        >
          Send
        </button>

        {loading && (
          <button
            onClick={() => controllerRef.current?.abort()}
            className="rounded-lg border px-3"
          >
            Stop
          </button>
        )}
      </div>

      {!accessToken && (
        <p className="mt-2 text-xs text-amber-700">
          Sign in to start a conversation.
        </p>
      )}
    </div>
  );
}
