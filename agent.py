"""A small tool-using agent (local Ollama model) instrumented with my tracer."""
import json, re, sys, urllib.request
from tracer import Tracer
OLLAMA = "http://127.0.0.1:11500/api/generate"; MODEL = "qwen2.5:1.5b"
PRICES = {"widget": 4.5, "gadget": 12.0, "gizmo": 7.25}

def llm(span, prompt, n=120):
    with span.tr.span("llm", "generation", model=MODEL, prompt=prompt[:300]) as g:
        r = json.load(urllib.request.urlopen(urllib.request.Request(OLLAMA, json.dumps({"model": MODEL, "prompt": prompt, "stream": False,
              "options": {"num_predict": n, "temperature": 0}}).encode(), {"Content-Type": "application/json"}), timeout=300))
        g.end(r["response"].strip(), r.get("prompt_eval_count", 0) + r.get("eval_count", 0)); return r["response"].strip()

def tool_price(tr, item):
    with tr.span("tool:price", "tool", item=item) as s:
        if item not in PRICES: raise KeyError(f"unknown item {item}")
        s.end(PRICES[item]); return PRICES[item]

def run(tr, question):
    with tr.span("agent", "trace", question=question) as root:
        with tr.span("plan", "step") as p:
            items = [w for w in re.findall(r"[a-z]+", question.lower()) if w.rstrip("s") in PRICES or w in ("doohickey",)]
            qty = [int(x) for x in re.findall(r"\d+", question)] or [1]; p.end({"items": items, "qty": qty})
        total, notes = 0.0, []
        for it, q in zip(items, qty + [1] * len(items)):
            try: total += tool_price(tr, it.rstrip("s")) * q
            except KeyError as e: notes.append(str(e))
        answer = llm(root, f"In one short sentence, tell a customer their total is ${total:.2f}" + (f" and that {'; '.join(notes)}." if notes else "."))
        root.end(answer); root.score("total_in_answer", float(f"{total:.2f}" in answer))
        root.score("had_tool_error", float(bool(notes)))
        return answer

if __name__ == "__main__":
    tr = Tracer(sys.argv[1] if len(sys.argv) > 1 else "docs/traces.jsonl")
    for q in ["What do 3 widgets cost?", "Price for 2 gadgets", "How much is 1 doohickey?"]:
        print(q, "->", run(tr, q)); tr.flush()
