"""LLM access layer: local Gemma via Ollama, optional cloud Gemma via OpenAI-compatible API,
plus a robust JSON extractor that survives markdown fences and filler text."""
import json
import re

import httpx
import ollama

from . import config


def chat_local(system_prompt: str, user_content: str) -> str:
    """Call the local Gemma model through Ollama."""
    response = ollama.chat(
        model=config.LOCAL_MODEL,
        messages=[{"role": "user", "content": f"{system_prompt}\n\n{user_content}"}],
    )
    return response["message"]["content"].strip()


def chat_cloud(system_prompt: str, user_content: str) -> str | None:
    """Call a cloud Gemma model via an OpenAI-compatible endpoint.
    Returns None if cloud is not configured or the call fails."""
    if not config.CLOUD_ENABLED:
        return None
    try:
        resp = httpx.post(
            f"{config.CLOUD_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {config.CLOUD_API_KEY}"},
            json={
                "model": config.CLOUD_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                "temperature": 0,
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:  # noqa: BLE001 - escalation must never crash the pipeline
        print(f"    [cloud escalation failed: {e}]")
        return None


def parse_json(text: str):
    """Extract a JSON value from a raw model response.
    Handles ```json fences, leading/trailing prose, and bare arrays or objects.
    Returns the parsed value, or None if nothing parseable is found."""
    if not text:
        return None

    # Strip reasoning/thinking traces some models emit (e.g. Gemma 4's
    # <thought>...</thought>) — they can contain stray braces that confuse
    # the balanced-span fallback below.
    text = re.sub(r"<thought>.*?</thought>", "", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)

    # Strip markdown code fences if present.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    candidate = fenced.group(1).strip() if fenced else text.strip()

    # Try a direct parse first.
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass

    # Fall back to grabbing the first balanced array or object.
    for open_ch, close_ch in (("[", "]"), ("{", "}")):
        start = candidate.find(open_ch)
        end = candidate.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(candidate[start : end + 1])
            except json.JSONDecodeError:
                continue
    return None
