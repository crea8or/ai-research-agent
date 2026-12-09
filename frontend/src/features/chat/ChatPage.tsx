import { useEffect, useRef, useState } from "react";
import { useAuth } from "../auth/authContext";
import { sendMessage } from "../../services/api/chat";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export function ChatPage() {
  const { accessToken, refreshAccessToken } = useAuth();
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<number>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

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

    setInput("");
    setError(null);

    setMessages((previous) => [
      ...previous,
      { role: "user", content: message },
    ]);

    setLoading(true);

    try {
      const result = await sendMessage(
        message,
        accessToken,
        refreshAccessToken,
        conversationId,
      );

      setConversationId(result.conversation_id);

      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: result.response },
      ]);
    } catch {
      setError("Unable to generate a response. Please try again.");
    } finally {
      setLoading(false);
    }
  }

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

        {loading && (
          <p className="text-sm text-slate-500">
            AI is thinking...
          </p>
        )}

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
}