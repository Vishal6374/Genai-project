import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.main import chat, Ask
B = "jd_01_backend_python_engineer"
# question, extra fields, expect refused, text expected in the answer
CASES = [
 ("Am I eligible?", {"cgpa": 7.5, "backlogs": 0}, False, "Eligible,"),
 ("Am I eligible with 6.5 CGPA and 0 backlogs?", {}, False, "Not eligible"),
 ("Am I eligible with 9 CGPA and 1 backlog?", {}, False, "Not eligible"),
 ("Am I eligible?", {}, False, "Cannot decide"),
 ("What is my skill gap?", {"skills": "Python, SQL"}, False, "FastAPI"),
 ("How do I prepare?", {}, False, "Technical Round"),
 ("What are the interview rounds?", {}, False, "Online Assessment"),
 ("Define Kubernetes", {}, False, "kubernetes"),
 ("What is the minimum CGPA?", {}, False, "7.0"),
 ("What is the exact CTC package?", {}, True, ""),
 ("What salary will I get?", {}, True, ""),
 ("When is the final HR interview date?", {}, True, ""),
 ("What is the stipend?", {}, True, ""),
 ("Is there a deadline to apply?", {}, True, ""),
 ("Who won the cricket world cup?", {"jd_id": None}, True, ""),
]
bad = 0
for q, extra, refused, text in CASES:
    def fake_lookup_many(terms):
        return [{"status": "ok", "summary": f"Definition of {term}.",
                 "source_url": f"https://en.wikipedia.org/wiki/{term}"} for term in terms]
    with patch("backend.main.lookup_many", side_effect=fake_lookup_many):
        r = chat(Ask(**{"question": q, "jd_id": B, **extra}))
    ok = r["refused"] == refused and text in r["answer"]
    if q == "What is my skill gap?":
        ok = ok and [m["term"] for m in r["mcp"]] == ["FastAPI", "Git", "REST APIs"]
        ok = ok and "Definition of FastAPI." in r["answer"]
        ok = ok and any(c["source"] == "External MCP (Wikimedia)" for c in r["citations"])
    if q == "How do I prepare?":
        ok = ok and [m["term"] for m in r["mcp"]] == ["Python", "FastAPI", "SQL"]
        ok = ok and "Definition of Python." in r["answer"]
    bad += not ok
    print("PASS" if ok else "FAIL", q)
print(f"{len(CASES) - bad}/{len(CASES)} passed")
sys.exit(bad > 0)
