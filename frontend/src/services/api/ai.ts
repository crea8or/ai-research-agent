const API_URL = import.meta.env.VITE_API_BASE_URL;

export async function generateAIResponse(prompt: string) {
  const response = await fetch(`${API_URL}/ai/generate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ prompt }),
  });

  if (!response.ok) {
    throw new Error("AI generation failed");
  }

  return response.json() as Promise<{ response: string }>;
}
