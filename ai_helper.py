"""ai_helper.py - every AI feature in Opsight.

Rule: the AI NEVER makes numbers. It only reads numbers the engine already worked out (the "facts"),
and check_numbers() flags any number in an AI answer that is not in those facts.
No key, no network or any error -> a plain template answer, so the app never breaks.

  ask(question, facts, history)  -> "Ask AI" chat page            (feature 1)
  explain(page, facts)           -> the (i) button on each page    (feature 2)
  draft_plan(problem)            -> "New problem" page: steps, causes, map, CSV template (feature 5)
"""
import json
import os
import re

import requests

URL = "https://integrate.api.nvidia.com/v1/chat/completions"     # NVIDIA's OpenAI-compatible chat endpoint
MODEL = 'nvidia/nemotron-3.5-lightning-30b-a3b'                          # any chat model listed on build.nvidia.com works here
KEY_NAME = "NVIDIA_API_KEY"

RULES = ("You are Opsight's analyst. Use ONLY the numbers in FACTS. Never invent, estimate or compute new numbers; "
         "if a number is not in FACTS, say you don't have it. Quote each number exactly as written in FACTS and say "
         "which fact it is (e.g. 'P90 cycle 133.0 min, n = 236'). Say 'linked to', never 'caused by'. "
         "Anything that is not a fact is a Hypothesis and must be labelled so. Easy words, short sentences.")


def get_key():
    """Key from .streamlit/secrets.toml (NVIDIA_API_KEY), else the same environment variable, else None."""
    try:
        import streamlit as st
        k = st.secrets.get(KEY_NAME)
        if k:
            return k
    except Exception:
        pass
    return os.getenv(KEY_NAME)


def _call(messages, key=None, temperature=0.2):
    """One chat call. Returns the text, or None on no key / any error."""
    key = key or get_key()
    if not key:
        return None
    try:
        r = requests.post(URL, headers={"Authorization": f"Bearer {key}"}, timeout=40,
                          json={"model": MODEL, "temperature": temperature, "max_tokens": 900, "messages": messages, "chat_template_kwargs": {"enable_thinking": False}})
        r.raise_for_status()
        return (r.json()["choices"][0]["message"].get("content") or "").strip() or None
    except Exception:
        return None


# ---------- facts: the only numbers the AI may use ----------
def facts_text(facts):
    """dict -> 'name: value' lines. Lists/dicts are written one item per line."""
    out = []
    for k, v in facts.items():
        if isinstance(v, dict):
            out += [f"{k} - {a}: {b}" for a, b in v.items()]
        else:
            out.append(f"{k}: {v}")
    return "\n".join(out)


_NUM = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?")


def _nums(text):
    vals = []
    for m in _NUM.findall(text or ""):
        try:
            vals.append(float(m.replace(",", "")))
        except ValueError:
            pass
    return vals


def check_numbers(text, facts):
    """Numbers in the AI text that are NOT in the facts (1% or 0.5 tolerance for rounding).
    Small counting numbers (0-10, like '3 steps' or list numbers) are allowed."""
    known = _nums(facts_text(facts))
    bad = []
    for x in _nums(text):
        if 0 <= x <= 10 and x == int(x):
            continue
        if not any(abs(x - k) <= max(0.5, abs(k) * 0.01) for k in known):
            bad.append(x)
    return sorted(set(bad))


# ---------- feature 1: Ask AI chat ----------
def ask(question, facts, history=(), key=None):
    """Returns (answer, used_ai, unverified_numbers)."""
    msgs = [{"role": "system", "content": RULES + "\n\nFACTS:\n" + facts_text(facts)}]
    for role, text in list(history)[-6:]:                      # last 3 questions and answers for context
        msgs.append({"role": role, "content": text})
    msgs.append({"role": "user", "content": question[:800]})
    ans = _call(msgs, key)
    if ans is None:
        return _ask_template(question, facts), False, []
    return ans, True, check_numbers(ans, facts)


def _ask_template(question, facts):
    q = question.lower()
    pick = [k for k in facts if any(w in k.lower() for w in q.replace("?", "").split() if len(w) > 3)]
    lines = [f"- {k}: {facts[k]}" for k in (pick or list(facts)[:6]) if not isinstance(facts[k], dict)]
    return "**No AI key, so here are the matching numbers from Opsight:**\n\n" + "\n".join(lines)


# ---------- feature 2: (i) explain this page ----------
PAGE_HELP = {
    "Overview": "the four daily KPIs (green/amber/red), line efficiency, the cycle-time ribbon and the likely Phase 1 result",
    "Causes": "the Pareto of delay causes, the fishbone (causes grouped by process step) and the drill-down table",
    "Operator × cause": "minutes lost per operator and per cause, compared with the team",
    "What-if": "the fix simulator: which fixes are on, extra batches, downtime, P90 and the rupee idle-wage cost",
    "Ask AI": "a chat that answers questions only from Opsight's numbers",
}


def explain(page, facts, key=None):
    """3 short points: what the page shows, what the numbers mean, what to look at next. Returns (text, used_ai, bad)."""
    msgs = [{"role": "system", "content": RULES + "\n\nFACTS:\n" + facts_text(facts)},
            {"role": "user", "content": f"Explain the '{page}' page of Opsight to a first-time viewer. It shows "
                                        f"{PAGE_HELP.get(page, 'process results')}. Give exactly 3 bullet points: "
                                        "1) what this page shows, 2) what these numbers mean, 3) what to check next. "
                                        "Max 25 words each."}]
    ans = _call(msgs, key)
    if ans is None:
        return _explain_template(page, facts), False, []
    return ans, True, check_numbers(ans, facts)


def _explain_template(page, facts):
    f = facts
    return (f"- **What it shows:** {PAGE_HELP.get(page, 'process results')}.\n"
            f"- **What it means:** {f.get('Bottleneck step', '-')} is the bottleneck, "
            f"{f.get('Bottleneck step minutes', '-')} of {f.get('Downtime minutes', '-')} downtime min "
            f"(n = {f.get('Cases in view', '-')}).\n"
            f"- **Check next:** the top cause, {f.get('Top cause', '-')}, then test a fix in the Fix simulator.\n\n"
            "_Template answer (no AI key)._")


# ---------- feature 5: New problem plan (steps, causes, map, CSV template) ----------
PLAN_PROMPT = ("You help diagnose process bottlenecks. For the problem below reply with JSON ONLY, no other text, "
               'in this shape: {"title": "...", "start": "start event", "end": "end event", "unit": "one unit of work", '
               '"steps": ["4 to 6 short step names in order"], '
               '"causes": {"<step name>": ["2 to 3 short likely delay causes"]}, '
               '"rework": "where work may loop back, or empty", '
               '"collect": ["3 to 5 tips on how to record the data"]}. '
               "Every cause is a Hypothesis. Never include numbers.\n\nProblem: ")


def template_plan(problem):
    return {"title": problem[:60] or "New process", "start": "Request arrives", "end": "Request completed",
            "unit": "One request", "steps": ["Arrive", "Wait in queue", "Serve", "Check", "Leave"],
            "causes": {"Wait in queue": ["Staff short", "Peak rush"], "Serve": ["Stock out", "Machine stop"],
                       "Check": ["Rework after a mistake"]},
            "rework": "Check back to Serve when something is wrong",
            "collect": ["One row per case", "Write start and end time for every case", "Note the reason for each stop, in minutes"]}


def _clean(plan):
    steps = [str(s)[:40] for s in plan.get("steps", []) if str(s).strip()][:6]
    if len(steps) < 2:
        raise ValueError("too few steps")
    causes = {s: [str(x)[:40] for x in plan.get("causes", {}).get(s, [])][:3] for s in steps}
    return {"title": str(plan.get("title", ""))[:80], "start": str(plan.get("start", ""))[:60],
            "end": str(plan.get("end", ""))[:60], "unit": str(plan.get("unit", ""))[:60], "steps": steps,
            "causes": causes, "rework": str(plan.get("rework", ""))[:120],
            "collect": [str(x)[:140] for x in plan.get("collect", [])][:5]}


def draft_plan(problem, key=None):
    """Returns (plan_dict, used_ai)."""
    problem = (problem or "").strip()[:1500]
    ans = _call([{"role": "user", "content": PLAN_PROMPT + problem}], key, temperature=0.3)
    if ans:
        try:
            return _clean(json.loads(re.search(r"\{.*\}", ans, re.S).group(0))), True
        except Exception:
            pass
    return _clean(template_plan(problem)), False


def plan_dot(plan):
    """Graphviz DOT text for the as-is map: start -> steps -> end, causes hanging off each step."""
    q = lambda s: '"' + str(s).replace('"', "'") + '"'
    lines = ['digraph G { rankdir=LR; bgcolor="transparent";',
             'node [shape=box, style="rounded,filled", fillcolor="#121a3a", color="#5b7cff", fontcolor="#e8ecff", fontname="Helvetica"];',
             'edge [color="#7d95ff"];']
    lines.append(f'start [label={q(plan["start"] or "Start")}, shape=oval, fillcolor="#1c3ad6"];')
    lines.append(f'end [label={q(plan["end"] or "End")}, shape=oval, fillcolor="#1c3ad6"];')
    prev = "start"
    for i, s in enumerate(plan["steps"]):
        lines.append(f"s{i} [label={q(s)}];")
        lines.append(f"{prev} -> s{i};")
        for j, c in enumerate(plan["causes"].get(s, [])):
            lines.append(f'c{i}_{j} [label={q(c)}, shape=note, fillcolor="#2a1530", color="#ff6b8a", fontcolor="#ffc2cf", fontsize=10];')
            lines.append(f'c{i}_{j} -> s{i} [style=dashed, color="#ff6b8a", arrowsize=.6];')
        prev = f"s{i}"
    lines.append(f"{prev} -> end;")
    lines.append("}")
    return "\n".join(lines)


def plan_csv(plan):
    """Empty data template (headers only). Column names match dataset.guess(), so it uploads straight back."""
    cols = ["Case ID", "Date", "Shift", "Staff", "Type", "Total min", "Ideal min"]
    seen = set()
    for s in plan["steps"]:
        for c in plan["causes"].get(s, []):
            name = f"{c} min"
            if name.lower() not in seen:
                seen.add(name.lower())
                cols.append(name)
    return ",".join('"' + c.replace('"', "'") + '"' if "," in c else c for c in cols) + "\n"


def draft(problem, key=None):
    """Old interface (kept so nothing else breaks): markdown text + used_ai."""
    plan, used = draft_plan(problem, key)
    body = "\n".join(f"- **{s}:** {', '.join(plan['causes'].get(s, [])) or '-'}" for s in plan["steps"])
    return f"**Hypothesis** for: {problem}\n\n{body}", used


def _json(ans):
    return json.loads(re.search(r"[\[{].*[\]}]", ans, re.S).group(0))


# ---------- feature 3: fix ideas for the top causes ----------
def fix_ideas(causes, facts, key=None):
    """causes: top cause names. Returns (list of {cause, whys[], fixes[]}, used_ai, bad_numbers)."""
    msgs = [{"role": "system", "content": RULES + "\n\nFACTS:\n" + facts_text(facts)},
            {"role": "user", "content": "For each cause below reply with JSON ONLY: a list of "
             '{"cause": "...", "whys": ["why 1", "why 2", "why 3"], "fixes": ["2 to 3 short practical fixes"]}. '
             "Each why digs one level deeper. No numbers. Everything is a Hypothesis.\nCauses: " + "; ".join(causes)}]
    ans = _call(msgs, key, temperature=0.3)
    if ans:
        try:
            out = [{"cause": str(x["cause"])[:60], "whys": [str(w)[:140] for w in x.get("whys", [])][:5],
                    "fixes": [str(f)[:120] for f in x.get("fixes", [])][:3]} for x in _json(ans)]
            if out:
                return out, True, check_numbers(ans, facts)
        except Exception:
            pass
    return [{"cause": c, "whys": ["Why does it happen? Ask the people on that step.", "Why is that? Look at the cases it hit.",
                                  "Why is that not caught early? Check for a missing rule or checklist."],
             "fixes": ["Standard checklist for this step", "Train the people most linked to it", "Track it daily on the KPI board"]}
            for c in causes], False, []


# ---------- feature 4: smart column matching ----------
def match_columns(df, roles_help, key=None):
    """AI suggests {role: column} and the cause columns. Only real column names are kept. Returns (roles, causes) or None."""
    cols = [str(c) for c in df.columns]
    sample = df.head(3).to_csv(index=False)[:1500]
    msgs = [{"role": "user", "content": "Match the columns of this table. Roles: "
             + "; ".join(f"{k} = {v}" for k, v in roles_help.items())
             + '. Reply with JSON ONLY: {"roles": {"<role>": "<column or null>"}, "causes": ["columns holding minutes lost to a delay cause"]}.'
             + f"\nColumns: {cols}\nFirst rows:\n{sample}"}]
    ans = _call(msgs, key, temperature=0)
    if not ans:
        return None
    try:
        j = _json(ans)
        roles = {r: c for r, c in j.get("roles", {}).items() if r in roles_help and c in cols}
        causes = [c for c in j.get("causes", []) if c in cols and c not in roles.values()]
        return roles, causes
    except Exception:
        return None


# ---------- feature 6: pilot verdict explained ----------
def explain_pilot(facts, key=None):
    msgs = [{"role": "system", "content": RULES + "\n\nFACTS:\n" + facts_text(facts)},
            {"role": "user", "content": "A pilot was run. Using FACTS, explain in 3 bullets: 1) did the fix deliver and by how much "
             "(quote predicted vs actual), 2) which cause minutes moved most (linked to, not caused by), "
             "3) the next action (keep, adjust or drop the fix). Max 30 words each."}]
    ans = _call(msgs, key)
    if ans is None:
        f = facts
        ok = f.get("Verdict", "")
        return (f"- **Result:** predicted {f.get('Predicted cycle min')} min, actual {f.get('Actual cycle min')} min "
                f"(n = {f.get('Pilot cases')}). {ok}.\n- **Look at:** the cause minutes before and during the pilot.\n"
                f"- **Next:** {'keep the fix and widen it' if 'worked' in ok else 'adjust the fix or try the next one on the ranked list'}.\n\n"
                "_Template answer (no AI key)._"), False, []
    return ans, True, check_numbers(ans, facts)


# ---------- feature 7: one-click executive summary ----------
def summary_report(facts, key=None):
    """Markdown summary for the report. Returns (markdown, used_ai, bad)."""
    msgs = [{"role": "system", "content": RULES + "\n\nFACTS:\n" + facts_text(facts)},
            {"role": "user", "content": "Write a one-page executive summary in markdown with these headings: "
             "## Problem, ## Key numbers (a short bullet list, each with n), ## Bottleneck, ## Top causes, "
             "## Recommended next step (as a 2-week pilot with a KPI target taken from FACTS), ## Limits "
             "(synthetic data, assumptions, linked-to not caused-by). Max 250 words."}]
    ans = _call(msgs, key)
    if ans is None:
        f = facts
        causes = f.get("Cause minutes (cases hit)", {})
        lines = "\n".join(f"- {k}: {v}" for k, v in list(causes.items())[:3])
        ans = (f"## Problem\nTime is lost to stops. Data: {f.get('Data')}.\n\n## Key numbers\n"
               f"- Downtime: {f.get('Downtime minutes')} of {f.get('Clock minutes')} clock min (n = {f.get('Cases in view')})\n"
               f"- Median / P90 cycle: {f.get('Median cycle min')} / {f.get('P90 cycle min')} min\n"
               f"- Line efficiency: {f.get('Line efficiency %')}%\n\n## Bottleneck\n{f.get('Bottleneck step')} "
               f"({f.get('Bottleneck step minutes')} min)\n\n## Top causes\n{lines}\n\n## Recommended next step\n"
               "Run a 2-week pilot on the top cause and compare P90 with today's.\n\n## Limits\n"
               "Synthetic rows add precision, not new truth. Results are linked to causes, not proof of cause.")
        return ans, False, []
    return ans, True, check_numbers(ans, facts)

