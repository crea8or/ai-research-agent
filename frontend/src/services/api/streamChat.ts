interface StreamOptions {
  message: string;
  accessToken: string;
  conversationId?: number;
  signal?: AbortSignal;
  onToken: (content: string) => void;
  onDone: (data: { conversation_id: number; total_tokens: number }) => void;
}

export async function streamChat({
  message,
  accessToken,
  conversationId,
  signal,
  onToken,
  onDone,
}: StreamOptions) {
  const response = await fetch(
    `${import.meta.env.VITE_API_BASE_URL}/ai/chat/stream`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({
        message,
        conversation_id: conversationId ?? null,
      }),
      signal,
    },
  );

  if (!response.ok) {
    throw new Error("Unable to start AI stream");
  }

  if (!response.body) {
    throw new Error("Streaming is not supported");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";
  let completed = false;

  function processEvent(block: string) {
    let event = "";
    let data = "";

    for (const line of block.split(/\r?\n/)) {
      if (line.startsWith("event:")) {
        event = line.slice(6).trim();
      }

      if (line.startsWith("data:")) {
        data += line.slice(5).trimStart();
      }
    }

    if (!data) return;

    const payload = JSON.parse(data);

    if (event === "token") {
      onToken(payload.content);
    } else if (event === "done") {
      completed = true;

      onDone({
        conversation_id: payload.conversation_id,
        total_tokens: payload.total_tokens,
      });
    } else if (event === "error") {
      throw new Error(payload.message);
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read();

      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      const blocks = buffer.split(/\r?\n\r?\n/);
      buffer = blocks.pop() ?? "";

      for (const block of blocks) {
        processEvent(block);
      }
    }

    buffer += decoder.decode();

    if (buffer.trim()) {
      processEvent(buffer);
    }

    if (!completed) {
      throw new Error("AI stream ended unexpectedly");
    }
  } finally {
    reader.releaseLock();
  }
}
