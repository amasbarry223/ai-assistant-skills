"""Côté serveur. Format "OpenAI compatible" (chat/completions)."""
import json
import httpx


async def stream_chat(base_url, model, messages, api_key=None):
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    finished = False
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream(
            "POST", base_url.rstrip("/") + "/chat/completions", headers=headers,
            json={"model": model, "messages": messages, "stream": True},
        ) as res:
            res.raise_for_status()
            async for line in res.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                choices = json.loads(data).get("choices") or [{}]
                text = (choices[0].get("delta") or {}).get("content")
                if text:
                    yield text
                finished = finished or bool(choices[0].get("finish_reason"))
    if not finished:
        raise RuntimeError("Flux LLM interrompu")
