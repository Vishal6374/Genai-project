"""Run once with internet so the demo definitions also work offline."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mcp_server.client import lookup
for t in ["kubernetes", "docker", "redis", "mcp", "kafka", "terraform", "python", "react"]:
    print(t, lookup(t)["status"])
