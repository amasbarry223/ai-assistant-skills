import { streamChat, type LLMConfig, type Msg } from "./llm";

type Options = {
  config: LLMConfig;
  systemPrompt: string;
  getUserId: (req: Request) => Promise<string | null>; // à brancher sur l'auth existante
  maxPerMinute?: number;
  augment?: (userId: string, messages: Msg[]) => Promise<Msg[]>; // RAG, voir rag.ts
};

// Handler standard Request -> Response (ex. route Next.js).
export function createChatHandler(o: Options) {
  const hits = new Map<string, number[]>(); // une seule instance ; sinon Redis
  return async function POST(req: Request): Promise<Response> {
    const user = await o.getUserId(req);
    if (!user) return new Response("Non autorisé", { status: 401 });

    const now = Date.now();
    const recent = (hits.get(user) ?? []).filter((t) => now - t < 60_000);
    if (recent.length >= (o.maxPerMinute ?? 10)) return new Response("Trop de requêtes", { status: 429 });
    hits.set(user, [...recent, now]);

    const body: any = await req.json().catch(() => null);
    const list: any = body?.messages;
    const valid =
      Array.isArray(list) && list.length > 0 && list.length <= 20 &&
      list.every((m) => (m?.role === "user" || m?.role === "assistant") &&
        typeof m.content === "string" && m.content.length <= 4000);
    if (!valid) return new Response("Requête invalide", { status: 400 });

    let messages: Msg[] = [
      { role: "system", content: o.systemPrompt },
      ...list.map((m: Msg) => ({ role: m.role, content: m.content })),
    ];
    if (o.augment) {
      try {
        messages = await o.augment(user, messages);
      } catch (e) {
        console.error(e);
        return new Response("Assistant indisponible", { status: 502 });
      }
    }
    const abort = new AbortController();
    const signal = AbortSignal.any([abort.signal, req.signal, AbortSignal.timeout(120_000)]);
    const stream = streamChat(o.config, messages, signal);

    let first: IteratorResult<string, void>;
    try {
      first = await stream.next();
    } catch (e) {
      console.error(e);
      return new Response("Assistant indisponible", { status: 502 });
    }
    const encoder = new TextEncoder();
    let pending: IteratorResult<string, void> | null = first;
    return new Response(
      new ReadableStream({
        async pull(c) {
          try {
            const r = pending ?? (await stream.next());
            pending = null;
            if (r.done) c.close();
            else c.enqueue(encoder.encode(r.value));
          } catch (e) {
            c.error(e);
          }
        },
        cancel: () => abort.abort(),
      }),
      { headers: { "Content-Type": "text/plain; charset=utf-8" } },
    );
  };
}
