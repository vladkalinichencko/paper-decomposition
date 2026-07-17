"""Minimal LLM backend: shells out to `claude -p` (uses your subscription, no API key).
Swap call_llm's body for anthropic SDK later if you want."""
import subprocess, json, re

def call_llm(prompt: str, system: str = "", model: str = "sonnet", timeout: int = 1200) -> str:
    cmd = ["claude", "-p", "--model", model]
    if system:
        cmd += ["--append-system-prompt", system]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"claude CLI failed: {r.stderr[:2000]}")
    return r.stdout.strip()

def call_llm_json(prompt: str, system: str = "", model: str = "sonnet"):
    out = call_llm(prompt + "\n\nReturn ONLY valid JSON, no markdown fences, no commentary.", system, model)
    # strip accidental fences
    m = re.search(r"```(?:json)?\s*(.*?)```", out, re.S)
    if m:
        out = m.group(1)
    start = min([i for i in (out.find("{"), out.find("[")) if i >= 0])
    return json.loads(out[start:])
