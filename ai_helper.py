import os
import requests

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
DEFAULT_MODEL = "meta/llama-3.3-70b-instruct"

PROMPT = (
    "You help diagnose process bottlenecks. For the problem below give: "
    "1) 4-6 process steps, 2) likely delay causes per step, 3) data columns to collect "
    "(ID, date, total min, ideal min, minutes per cause). Label everything Hypothesis. "
    "Never invent numbers.\n\nProblem: "
)


def draft(problem, key=None, model=None):
    key = (key or os.getenv("NVIDIA_API_KEY") or "").strip()
    model = (model or os.getenv("NVIDIA_MODEL") or DEFAULT_MODEL).strip()
    if not key:
        return template(problem), False, "Missing NVIDIA_API_KEY"
    try:
        r = requests.post(
            NVIDIA_URL,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            timeout=30,
            json={
                "model": model,
                "temperature": 0.3,
                "messages": [{"role": "user", "content": PROMPT + problem}],
            },
        )
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"].strip()
        if not content:
            return template(problem), False, "Empty response from NVIDIA API"
        return content, True, f"NVIDIA NIM ({model})"
    except requests.HTTPError as exc:
        code = exc.response.status_code if exc.response is not None else "HTTP"
        return template(problem), False, f"NVIDIA API error ({code})"
    except Exception as exc:
        return template(problem), False, f"Fallback: {type(exc).__name__}"


def template(problem):
    return (
        f"**Hypothesis (template, no AI)** for: {problem}\n\n"
        "1. Steps: arrive, wait, serve, check, leave\n"
        "2. Causes to test: staff short, stock out, rework, machine stop\n"
        "3. Collect per case: ID, date, total min, ideal min, minutes per cause"
    )