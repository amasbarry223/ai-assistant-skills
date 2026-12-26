// Côté serveur uniquement. Format "OpenAI compatible" (chat/completions).
export type Msg = { role: "system" | "user" | "assistant"; content: string };
export type LLMConfig = { baseUrl: string; model: string; apiKey?: string };

export async function* streamChat(cfg: LLMConfig, messages: Msg[], signal?: AbortSignal) {
  const res = await fetch(`${cfg.baseUrl.replace(/\/+$/, "")}/chat/completions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(cfg.apiKey ? { Authorization: `Bearer ${cfg.apiKey}` } : {}),
    },
    body: JSON.stringify({ model: cfg.model, messages, stream: true }),
    signal,
  });
  if (!res.ok || !res.body) throw new Error(`LLM HTTP ${res.status}`);

  const decoder = new TextDecoder();
  let buffer = "";
  let finished = false;
  for await (const chunk of res.body as any as AsyncIterable<Uint8Array>) {
    buffer += decoder.decode(chunk, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (!line.startsWith("data:")) continue;
      const data = line.slice(5).trim();
      if (data === "[DONE]") return;
      const choice = JSON.parse(data).choices?.[0];
      if (choice?.delta?.content) yield choice.delta.content as string;
      if (choice?.finish_reason) finished = true;
    }
  }
  if (!finished) throw new Error("Flux LLM interrompu");
}
