"""A tiny tracer: nested spans with timing, inputs, outputs, token counts and scores, saved as JSONL."""
import json, time, uuid, contextvars
_current = contextvars.ContextVar("span", default=None)

class Tracer:
    def __init__(self, path):
        self.path, self.spans = path, []
    def span(self, name, kind="step", **inp):
        return _Span(self, name, kind, inp)
    def flush(self):
        with open(self.path, "a") as f:
            for s in self.spans: f.write(json.dumps(s) + "\n")
        self.spans = []

class _Span:
    def __init__(self, tr, name, kind, inp):
        self.tr, self.d = tr, {"id": uuid.uuid4().hex[:8], "name": name, "kind": kind, "input": inp, "output": None,
                                "tokens": 0, "scores": {}, "error": None}
    def __enter__(self):
        parent = _current.get(); self.d["parent"] = parent.d["id"] if parent else None
        self.d["trace"] = parent.d["trace"] if parent else self.d["id"]
        self._tok = _current.set(self); self.t0 = time.perf_counter(); self.d["start"] = time.time(); return self
    def __exit__(self, et, ev, tb):
        self.d["ms"] = round((time.perf_counter() - self.t0) * 1000, 1)
        if ev: self.d["error"] = f"{et.__name__}: {ev}"
        _current.reset(self._tok); self.tr.spans.append(self.d); return False
    def end(self, output=None, tokens=0): self.d["output"] = output; self.d["tokens"] += tokens
    def score(self, name, value): self.d["scores"][name] = value

def load(path):
    spans = [json.loads(l) for l in open(path)]; traces = {}
    for s in spans: traces.setdefault(s["trace"], []).append(s)
    return traces
