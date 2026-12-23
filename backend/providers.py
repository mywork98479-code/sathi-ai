import json
from typing import Any, AsyncIterator
from urllib.parse import quote, urlparse
import httpx

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "gemini": "gemini-3.5-flash-lite",
    "groq": "llama-3.3-70b-versatile",
    "ollama": "llama3.2",
}

DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "groq": "https://api.groq.com/openai/v1",
    "ollama": "http://localhost:11434",
}


def validate_base_url(provider: str, url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if provider == "ollama":
        if parsed.scheme not in ("http", "https") or host not in ("localhost", "127.0.0.1"):
            raise ValueError("Ollama baseUrl must be localhost or 127.0.0.1")
        return url
    if parsed.scheme != "https" or not host or host in ("localhost", "127.0.0.1", "169.254.169.254"):
        raise ValueError(f"Unsafe or non-HTTPS baseUrl for {provider}")
    return url


def build_provider_request(
    config: dict[str, Any], messages: list[dict[str, str]], system_prompt: str = ""
) -> dict[str, Any]:
    provider = config.get("provider", "gemini")
    model = (config.get("model") or DEFAULT_MODELS.get(provider, "")).strip()
    raw_base = (config.get("baseUrl") or DEFAULT_BASE_URLS.get(provider, "")).rstrip("/")
    base_url = validate_base_url(provider, raw_base)
    api_key = (config.get("apiKey") or "").strip()

    if provider in ("openai", "groq"):
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        api_messages.extend({"role": m["role"], "content": m["content"]} for m in messages)
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return {
            "format": "openai",
            "url": f"{base_url}/chat/completions",
            "headers": headers,
            "body": {"model": model, "messages": api_messages, "stream": True},
        }

    if provider == "gemini":
        contents = [
            {
                "role": "model" if m["role"] == "assistant" else "user",
                "parts": [{"text": m["content"]}],
            }
            for m in messages
        ]
        body: dict[str, Any] = {"contents": contents}
        if system_prompt:
            body["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        return {
            "format": "gemini",
            "url": f"{base_url}/models/{quote(model, safe='')}:streamGenerateContent?alt=sse&key={quote(api_key, safe='')}",
            "headers": {"Content-Type": "application/json"},
            "body": body,
        }

    if provider == "ollama":
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        api_messages.extend({"role": m["role"], "content": m["content"]} for m in messages)
        return {
            "format": "ollama",
            "url": f"{base_url}/api/chat",
            "headers": {"Content-Type": "application/json"},
            "body": {"model": model, "messages": api_messages, "stream": True},
        }

    raise ValueError(f"Unsupported provider: {provider}")


def extract_delta(fmt: str, parsed: dict[str, Any]) -> str:
    if fmt == "openai":
        choices = parsed.get("choices") or []
        if choices:
            return (choices[0].get("delta") or {}).get("content") or ""
        return ""
    if fmt == "gemini":
        cands = parsed.get("candidates") or []
        if cands:
            parts = (cands[0].get("content") or {}).get("parts") or []
            return "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        return ""
    if fmt == "ollama":
        return (parsed.get("message") or {}).get("content") or ""
    return ""


async def stream_chat_completion(
    config: dict[str, Any], messages: list[dict[str, str]], system_prompt: str = ""
) -> AsyncIterator[str]:
    req = build_provider_request(config, messages, system_prompt)
    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST", req["url"], headers=req["headers"], json=req["body"]
        ) as res:
            if res.status_code >= 400:
                err_text = (await res.aread()).decode("utf-8", errors="ignore")
                raise RuntimeError(f"Provider error ({res.status_code}): {err_text[:300]}")

            async for raw_line in res.aiter_lines():
                line = raw_line.strip()
                if not line:
                    continue
                if req["format"] == "ollama":
                    try:
                        parsed = json.loads(line)
                        delta = extract_delta("ollama", parsed)
                        if delta:
                            yield delta
                    except json.JSONDecodeError:
                        continue
                    continue

                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload or payload == "[DONE]":
                    continue
                try:
                    parsed = json.loads(payload)
                    delta = extract_delta(req["format"], parsed)
                    if delta:
                        yield delta
                except json.JSONDecodeError:
                    continue
