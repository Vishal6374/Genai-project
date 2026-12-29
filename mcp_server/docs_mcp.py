"""MCP server: read-only Wikimedia definition lookup with a local cache."""
import json, re
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ExternalDocsMCP")
CACHE = Path(__file__).with_name("cache.json")
ALIAS = {"python": "Python (programming language)", "java": "Java (programming language)",
         "react": "React (software)", "c": "C (programming language)", "swift": "Swift (programming language)",
         "rust": "Rust (programming language)", "docker": "Docker (software)", "git": "Git",
         "spring boot": "Spring Boot", "unity": "Unity (game engine)", "apex": "Salesforce Apex",
         "mcp": "Model Context Protocol", "excel": "Microsoft Excel", "selenium": "Selenium (software)",
         "terraform": "Terraform (software)", "kafka": "Apache Kafka"}

@mcp.tool()
def lookup_skill_definition(term: str) -> str:
    """Return a JSON definition of a technical skill."""
    key = re.sub(r"[^a-z0-9 +#./-]", "", term.lower()).strip()[:60]
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    if key in cache:
        return json.dumps({"status": "cached", **cache[key]})
    title = ALIAS.get(key, key)
    try:
        params = urlencode({
            "action": "query", "format": "json", "formatversion": "2",
            "prop": "extracts|pageprops", "exintro": "1", "explaintext": "1",
            "redirects": "1", "titles": title,
        })
        request = Request(
            f"https://en.wikipedia.org/w/api.php?{params}",
            headers={
                "Accept": "application/json",
                "User-Agent": "PlacementPrepAssistant/1.0 (educational project)",
            },
        )
        with urlopen(request, timeout=5) as response:
            d = json.loads(response.read().decode("utf-8"))
        page = d["query"]["pages"][0]
        if page.get("missing") is not None or "disambiguation" in page.get("pageprops", {}) or not page.get("extract"):
            raise ValueError("ambiguous or empty")
        source_title = quote(page["title"].replace(" ", "_"), safe="")
        entry = {
            "summary": page["extract"],
            "source_url": f"https://en.wikipedia.org/wiki/{source_title}",
        }
    except Exception:
        return json.dumps({"status": "fallback", "summary": "No definition could be fetched for this term."})
    cache[key] = entry
    CACHE.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    return json.dumps({"status": "ok", **entry})

if __name__ == "__main__":
    mcp.run()
