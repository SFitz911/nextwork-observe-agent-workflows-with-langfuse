import os, sys, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tracer, agent, viewer

def fake_llm(span, prompt, n=120):
    with span.tr.span("llm", "generation") as g:
        ans = "Your total is $" + prompt.split("$")[1].split(" ")[0].rstrip("."); g.end(ans, 10); return ans

def test_nesting_errors_scores_and_view(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "llm", fake_llm)
    p = str(tmp_path / "t.jsonl"); tr = tracer.Tracer(p)
    agent.run(tr, "What do 3 widgets cost?"); agent.run(tr, "How much is 1 doohickey?"); tr.flush()
    traces = tracer.load(p); assert len(traces) == 2
    for spans in traces.values():
        root = [s for s in spans if s["parent"] is None]; assert len(root) == 1
        ids = {s["id"] for s in spans}; assert all(s["parent"] in ids for s in spans if s["parent"])
    a, b = traces.values()
    ra = next(s for s in a if s["parent"] is None); assert ra["scores"] == {"total_in_answer": 1.0, "had_tool_error": 0.0}
    assert "13.50" in ra["output"]
    assert any(s["error"] and "doohickey" in s["error"] for s in b)
    assert viewer.render(p, str(tmp_path / "v.html")) == 2 and "err" in open(tmp_path / "v.html").read()

def test_exception_is_recorded_and_reraised(tmp_path):
    tr = tracer.Tracer(str(tmp_path / "x.jsonl"))
    with pytest.raises(RuntimeError):
        with tr.span("boom"): raise RuntimeError("bad")
    assert tr.spans[0]["error"] == "RuntimeError: bad" and tr.spans[0]["ms"] >= 0
