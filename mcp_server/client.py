import asyncio, json, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def _call_many(terms):
    p = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("docs_mcp.py"))])
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            results = []
            for term in terms:
                res = await s.call_tool("lookup_skill_definition", {"term": term})
                results.append(json.loads(res.content[0].text))
            return results

def lookup(term):
    return lookup_many([term])[0]

def lookup_many(terms):
    if not terms:
        return []
    try:
        return asyncio.run(asyncio.wait_for(_call_many(terms), 20))
    except Exception:
        return [{"status": "error", "summary": "The external docs service is unavailable."}
                for _ in terms]
