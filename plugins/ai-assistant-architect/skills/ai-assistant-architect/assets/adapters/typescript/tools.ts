import { randomUUID } from "node:crypto";

export type Tool = {
  description: string;
  parameters: object; // JSON Schema
  writes?: boolean; // absent = écriture, donc confirmation
  run: (userId: string, args: any) => unknown; // doit valider args et vérifier les droits
};
type Tools = Record<string, Tool>;
type Cfg = { baseUrl: string; model: string; apiKey?: string };
const pending = new Map<string, { userId: string; name: string; args: any; expires: number }>();

export async function runAgent(cfg: Cfg, input: any[], userId: string, tools: Tools, maxSteps = 4) {
  const messages = [...input];
  const specs = Object.entries(tools).map(([name, t]) => ({
    type: "function", function: { name, description: t.description, parameters: t.parameters },
  }));
  for (let step = 0; step < maxSteps; step++) {
    const res = await fetch(`${cfg.baseUrl.replace(/\/+$/, "")}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(cfg.apiKey ? { Authorization: `Bearer ${cfg.apiKey}` } : {}) },
      body: JSON.stringify({ model: cfg.model, messages, tools: specs }),
      signal: AbortSignal.timeout(120_000),
    });
    if (!res.ok) throw new Error(`LLM HTTP ${res.status}`);
    const reply = ((await res.json()) as any).choices[0].message;
    if (!reply.tool_calls?.length) return { text: (reply.content ?? "") as string };
    messages.push(reply);
    for (const call of reply.tool_calls) {
      let result: unknown;
      try {
        const name: string = call.function.name;
        if (!Object.hasOwn(tools, name)) throw new Error("Outil inconnu");
        const args = JSON.parse(call.function.arguments || "{}");
        if (tools[name].writes !== false) {
          const id = randomUUID();
          pending.set(id, { userId, name, args, expires: Date.now() + 300_000 });
          return { confirm: { id, tool: name, args } };
        }
        result = await tools[name].run(userId, args);
      } catch {
        result = { error: "Appel d'outil refusé ou invalide" };
      }
      messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result ?? null) });
    }
  }
  return { text: "Je n'ai pas pu terminer cette demande." };
}

// À appeler depuis une route authentifiée, sur clic de l'utilisateur.
export async function confirmAction(id: string, userId: string, tools: Tools) {
  const p = pending.get(id);
  if (!p || p.userId !== userId || p.expires < Date.now()) throw new Error("Action inconnue ou expirée");
  pending.delete(id); // usage unique
  return tools[p.name].run(userId, p.args);
}
