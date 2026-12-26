// Navigateur. Aucune clé ici.
export async function ask(
  messages: { role: "user" | "assistant"; content: string }[],
  onText: (full: string) => void,
  url = "/api/chat",
) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });
  if (!res.ok || !res.body) throw new Error(`Erreur ${res.status}`);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let full = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return full;
    full += decoder.decode(value, { stream: true });
    onText(full);
  }
}
