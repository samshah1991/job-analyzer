"""Talks to the local Ollama server. Nothing here leaves your laptop."""
import json
import os

import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("JOB_MODEL", "gemma4:12b")


class LLMError(Exception):
    pass


def _fits(data, schema: dict) -> bool:
    """True if `data` has the shape `schema` asks for."""
    kind = schema.get("type")
    if kind == "object":
        props = schema.get("properties", {})
        return (isinstance(data, dict) and all(k in data for k in schema.get("required", []))
                and all(_fits(data[k], v) for k, v in props.items() if k in data))
    if kind == "array":
        return isinstance(data, list) and all(_fits(x, schema["items"]) for x in data)
    if kind == "string":
        return isinstance(data, str) and data in schema.get("enum", [data])
    if kind == "number":
        return isinstance(data, (int, float))
    return True


def ask_json(system: str, user: str, schema: dict) -> dict:
    """Ask the model and get back JSON that follows `schema`."""
    # Ollama's forced-JSON mode (`format`) sometimes cuts an answer off half way, and asking
    # the same way fails again. So later tries describe the shape in words instead.
    described = f"{system}\nReply with only JSON matching this schema, no other text:\n{json.dumps(schema)}"
    for forced, temperature in ((True, 0), (False, 0), (False, 0.3)):
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system if forced else described},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "think": False,
            # num_ctx: the default can silently cut long input. num_predict: stops endless answers.
            "options": {"temperature": temperature, "num_ctx": 16384, "num_predict": 4096},
        }
        if forced:
            payload["format"] = schema
        try:
            r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
        except requests.ConnectionError:
            raise LLMError("Cannot reach Ollama. Open the Ollama app and try again.")
        except requests.Timeout:
            raise LLMError("The model took too long. Close heavy apps and try again.")
        if r.status_code == 404:
            raise LLMError(f"The model is not downloaded. In Terminal run: ollama pull {MODEL}")
        if r.status_code != 200:
            raise LLMError(f"Ollama error {r.status_code}: {r.text[:300]}")
        try:
            text = r.json()["message"]["content"]
            data = json.loads(text[text.find("{"):text.rfind("}") + 1])
        except (KeyError, ValueError):
            continue
        if _fits(data, schema):
            return data
    raise LLMError("The model returned an unreadable answer. Please run it again.")


# Small helpers to keep schemas short.
STR = {"type": "string"}
NUM = {"type": "number"}


def arr(items: dict) -> dict:
    return {"type": "array", "items": items}


def obj(**props) -> dict:
    return {"type": "object", "properties": props, "required": list(props)}


def enum(*values) -> dict:
    return {"type": "string", "enum": list(values)}
