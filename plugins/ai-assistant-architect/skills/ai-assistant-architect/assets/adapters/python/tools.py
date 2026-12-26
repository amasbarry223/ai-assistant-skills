"""Boucle d'outils. Les écritures ne s'exécutent qu'après confirmation de l'utilisateur."""
import json
import secrets
import time
import httpx

# nom -> {description, parameters (JSON Schema), run(user_id, args), writes: bool}
# run() doit valider args et vérifier les droits de user_id.
TOOLS = {}
_pending = {}  # une seule instance ; sinon Redis


async def run_agent(base_url, model, messages, user_id, api_key=None, tools=TOOLS, max_steps=4):
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    specs = [{"type": "function", "function": {"name": n, "description": t["description"],
              "parameters": t["parameters"]}} for n, t in tools.items()]
    messages = list(messages)
    async with httpx.AsyncClient(timeout=120) as client:
        for _ in range(max_steps):
            r = await client.post(base_url.rstrip("/") + "/chat/completions", headers=headers,
                                  json={"model": model, "messages": messages, "tools": specs})
            r.raise_for_status()
            reply = r.json()["choices"][0]["message"]
            calls = reply.get("tool_calls")
            if not calls:
                return {"text": reply.get("content") or ""}
            messages.append(reply)
            for call in calls:
                name = call["function"]["name"]
                try:
                    args = json.loads(call["function"]["arguments"] or "{}")
                    tool = tools[name]
                    if tool.get("writes", True):  # par défaut, un outil est une écriture
                        action = secrets.token_urlsafe(16)
                        _pending[action] = (user_id, name, args, time.monotonic() + 300)
                        return {"confirm": {"id": action, "tool": name, "args": args}}
                    result = tool["run"](user_id, args)
                except Exception:
                    result = {"error": "Appel d'outil refusé ou invalide"}
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": json.dumps(result, ensure_ascii=False)})
    return {"text": "Je n'ai pas pu terminer cette demande."}


def confirm(action, user_id, tools=TOOLS):
    """À appeler depuis une route authentifiée, sur clic de l'utilisateur."""
    entry = _pending.get(action)
    if not entry or entry[0] != user_id or entry[3] < time.monotonic():
        raise PermissionError("Action inconnue ou expirée")
    del _pending[action]  # usage unique
    return tools[entry[1]]["run"](user_id, entry[2])
