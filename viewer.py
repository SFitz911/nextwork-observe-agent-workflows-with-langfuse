"""Turn traces.jsonl into a static HTML waterfall plus a summary table."""
import html, sys
from tracer import load
def render(path, out):
    traces = load(path); rows, parts = [], []
    for tid, spans in traces.items():
        root = next(s for s in spans if s["parent"] is None); t0 = root["start"]; total = root["ms"] or 1
        toks = sum(s["tokens"] for s in spans); errs = [s for s in spans if s["error"]]
        rows.append(f"<tr><td>{html.escape(root['input']['question'])}</td><td>{root['ms']}</td><td>{toks}</td><td>{len(errs)}</td><td>{root['scores']}</td></tr>")
        bars = "".join(f"<div class='bar {s['kind']}{' err' if s['error'] else ''}' style='margin-left:{(s['start']-t0)*1000/total*100:.1f}%;width:{max(s['ms']/total*100,0.5):.1f}%'>"
                       f"{html.escape(s['name'])} {s['ms']} ms{' · '+html.escape(s['error']) if s['error'] else ''}</div>"
                       for s in sorted(spans, key=lambda s: s["start"]))
        parts.append(f"<h3>{html.escape(root['input']['question'])}</h3><p>{html.escape(str(root['output']))}</p>{bars}")
    open(out, "w").write("<meta charset=utf-8><title>Traces</title><style>body{font:14px sans-serif;margin:24px}td,th{padding:4px 10px;border-bottom:1px solid #ddd}"
        ".bar{background:#6b8afd;color:#fff;margin:3px 0;padding:2px 4px;white-space:nowrap;font-size:12px}.generation{background:#2e9e6b}.tool{background:#d98b2b}.err{background:#c33}</style>"
        "<h2>Agent traces</h2><table><tr><th>question</th><th>ms</th><th>tokens</th><th>errors</th><th>scores</th></tr>" + "".join(rows) + "</table>" + "".join(parts))
    return len(traces)
if __name__ == "__main__": print(render(sys.argv[1], sys.argv[2]), "traces")
