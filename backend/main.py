import re
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pypdf import PdfReader
from mcp_server.client import lookup, lookup_many

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="Placement Prep Assistant")

def load():
    jds = {}
    for p in sorted((ROOT / "data/jds").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        get = lambda k: re.search(rf"{k}: (.+)", t).group(1)
        jds[p.stem] = {"role": get("Role"), "required": get("Required Skills").split(", "),
                       "nice": get("Nice-to-Have Skills").split(", "), "elig": get("Eligibility"),
                       "cgpa": float(re.search(r"CGPA ([\d.]+)", t).group(1))}
    text = " ".join(PdfReader(ROOT / "data/company_faq.pdf").pages[0].extract_text().split())
    return jds, [s for s in re.split(r"(?<=\.) (?=[A-Z])", text) if s]

JDS, FAQ = load()
SKILLS = {s.lower() for j in JDS.values() for s in j["required"] + j["nice"]}
BLOCKED = re.compile(r"\b(ctc|salar\w*|stipend|lpa|compensation|pay|paid|earn|date|dates|when|deadline|schedule)\b"
                     r"|\b(what|how much)\b.{0,30}\bpackage\b|\bpackage (offered|amount)", re.I)
STOP = set("the a an is are am i my me for of to in on and or what how do does can this that with be it you about".split())

class Ask(BaseModel):
    question: str
    jd_id: str | None = None
    skills: str = ""
    cgpa: float | None = None
    backlogs: int | None = None
    graduation_year: int | None = None

def cite(source, snippet, url=None):
    return {"source": source, "snippet": snippet, "url": url}

def faq(word):
    return [cite(f"company_faq.pdf #{i}", s) for i, s in enumerate(FAQ) if word in s.lower()]

def words(t):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9+#]+", t.lower()) if w not in STOP}

@app.get("/")
def home():
    return FileResponse(ROOT / "frontend/index.html")

@app.get("/jds")
def jds():
    return {k: v["role"] for k, v in JDS.items()}

@app.post("/chat")
def chat(a: Ask):
    q = a.question.lower().strip()
    out = {"answer": "", "refused": False, "citations": [], "mcp": [], "matched": [], "missing": [],
           "skill_definitions": []}
    if BLOCKED.search(q):
        out.update(refused=True, answer="I can't answer that. Salary and interview or drive dates are not listed in the provided documents. Please ask the placement cell.",
                   citations=faq("not listed"))
        return out
    named = [k for k, v in JDS.items() if v["role"].lower() in q]
    jid = named[0] if named else a.jd_id if a.jd_id in JDS else None
    jd = JDS.get(jid)
    parts, cites = [], out["citations"]

    m = re.search(r"\b(define|what is|what's|explain)\s+(?:an? |the )?([a-z0-9+#./ -]+)", q)
    if m:
        term = re.split(r"\s+(?:for|in|and)\b", m.group(2))[0].strip(" .")
        if term in SKILLS or m.group(1) == "define":
            r = lookup(term)
            out["mcp"].append({"term": term, **r})
            if r.get("status") in {"ok", "cached"}:
                out["skill_definitions"].append({
                    "term": term,
                    "definition": r["summary"],
                    "prep_plan": f"Review the fundamentals, complete a hands-on exercise with {term}, "
                                 f"then explain how it applies to {jd['role'] if jd else 'your target role'}.",
                    "source_url": r.get("source_url"),
                })
                parts.append(f"Definition and prep plan for {term} are shown below.")
            else:
                parts.append(f"{term}: {r['summary']}")
            if r.get("source_url"):
                cites.append(cite("External MCP (Wikipedia)", r["summary"][:220], r["source_url"]))

    elig = re.search(r"eligib|cgpa|backlog|arrear|qualify|batch", q)
    gap = re.search(r"gap|missing|lack|skills?\b.*\b(need|required)|required skills", q)
    prep = re.search(r"prep|round|interview|study|roadmap", q)

    if elig:
        c = re.search(r"([\d.]+)\s*cgpa|cgpa\s*(?:of|is|:)?\s*(\d+(?:\.\d+)?)", q)
        cgpa = float((c.group(1) or c.group(2)).strip(".")) if c and (c.group(1) or c.group(2)).strip(".") else a.cgpa
        b = re.search(r"(\d+|no)\s+(?:active\s+)?(?:backlog|arrear)", q)
        backlogs = (0 if b.group(1) == "no" else int(b.group(1))) if b else a.backlogs
        year = re.search(r"\b(20\d{2})\b", q)
        graduation_year = int(year.group(1)) if year else a.graduation_year
        need = jd["cgpa"] if jd else 7.0
        name = jd["role"] if jd else "the general company rule"
        if ((cgpa is not None and cgpa < need) or (backlogs or 0) > 0 or
                (graduation_year is not None and graduation_year != 2027)):
            verdict = "Not eligible"
        elif cgpa is None or backlogs is None or graduation_year is None:
            verdict = "Cannot decide yet (provide CGPA, backlogs, and graduation year)"
        else:
            verdict = "Eligible"
        parts.append(f"{verdict}. For {name}: minimum CGPA {need}, 0 active backlogs, graduating in 2027.")
        cites += [cite(f"{jid}.md #eligibility", jd["elig"])] if jd else faq("cgpa")
        cites += faq("batch") + faq("arrears")

    if gap or (prep and jd):
        if not jd:
            parts.append("Choose a role to see your skill gap.")
        else:
            have = {s.strip().lower() for s in a.skills.split(",")}
            out["matched"] = [s for s in jd["required"] if s.lower() in have]
            out["missing"] = [s for s in jd["required"] if s.lower() not in have]
            parts.append(f"{jd['role']} requires {', '.join(jd['required'])}. "
                         f"Study first: {', '.join(out['missing']) or 'nothing missing, revise your projects'}. "
                         f"Nice to have: {', '.join(jd['nice'])}.")
            cites.append(cite(f"{jid}.md #skills", f"Required Skills: {', '.join(jd['required'])}"))
            terms = out["missing"][:3]
            if prep and not terms:
                terms = jd["required"][:3]
            results = lookup_many(terms)
            for term, result in zip(terms, results):
                out["mcp"].append({"term": term, **result})
                if result.get("status") in {"ok", "cached"}:
                    summary = result.get("summary", "")
                    out["skill_definitions"].append({
                        "term": term,
                        "definition": summary,
                        "prep_plan": f"Review the fundamentals, complete a hands-on exercise with {term}, "
                                     f"then explain how it applies to the {jd['role']} role.",
                        "source_url": result.get("source_url"),
                    })
                    if result.get("source_url"):
                        cites.append(cite("External MCP (Wikimedia)", f"{term}: {summary[:220]}",
                                          result["source_url"]))
            if out["skill_definitions"]:
                parts.append("Skill definitions and focused prep plans are shown below.")
    if prep:
        hits = faq("interview rounds") + faq("preparation:")
        parts += [h["snippet"] for h in hits]
        cites += hits

    if not parts:
        chunks = [(f"company_faq.pdf #{i}", s) for i, s in enumerate(FAQ)]
        chunks += [(f"{k}.md", f"{v['role']}. Required: {', '.join(v['required'])}. Nice to have: {', '.join(v['nice'])}. {v['elig']}")
                   for k, v in JDS.items()]
        qw = words(q)
        score, src, text = max((len(qw & words(t)), s, t) for s, t in chunks)
        if qw and score / len(qw) >= 0.5:
            parts.append(text)
            cites.append(cite(src, text))
        else:
            out["refused"] = True
            parts.append("I can't find that in the job descriptions or the FAQ.")
    out["answer"] = "\n\n".join(parts)
    return out
