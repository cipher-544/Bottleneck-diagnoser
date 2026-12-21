"""ai_helper.py - the "New problem" AI tab.
draft(problem) asks the NVIDIA API (build.nvidia.com) for process steps, likely causes and data to collect. Everything is labelled Hypothesis.
No key, no network or any error -> a plain template is returned instead, so the tab never breaks.
"""
import os

import requests

URL = "https://integrate.api.nvidia.com/v1/chat/completions"     # NVIDIA's OpenAI-compatible chat endpoint
MODEL = "meta/llama-3.3-70b-instruct"                           # any chat model listed on build.nvidia.com works here
KEY_NAME = "NVIDIA_API_KEY"
PROMPT = ("You help diagnose process bottlenecks. For the problem below give: "
          "1) 4-6 process steps, 2) likely delay causes per step, 3) data columns to collect "
          "(ID, date, total min, ideal min, minutes per cause). Label everything Hypothesis. "
          "Never invent numbers.\n\nProblem: ")


def get_key():
    """Key from .streamlit/secrets.toml (NVIDIA_API_KEY), else the same environment variable, else None.
    st.secrets raises when there is no secrets file, so it is wrapped."""
    try:
        import streamlit as st
        k = st.secrets.get(KEY_NAME)
        if k:
            return k
    except Exception:
        pass
    return os.getenv(KEY_NAME)


def draft(problem, key=None):
    """Returns (markdown_text, used_ai)."""
    problem = (problem or "").strip()[:1500]
    key = key or get_key()
    if not key:
        return template(problem), False
    try:
        r = requests.post(URL, headers={"Authorization": f"Bearer {key}"}, timeout=30,
                          json={"model": MODEL, "temperature": 0.3,
                                "messages": [{"role": "user", "content": PROMPT + problem}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"], True
    except Exception:
        return template(problem), False


def template(problem):
    return (f"**Hypothesis (template, no AI)** for: {problem}\n\n"
            "1. Steps: arrive, wait, serve, check, leave\n"
            "2. Causes to test: staff short, stock out, rework, machine stop\n"
            "3. Collect per case: ID, date, total min, ideal min, minutes per cause")