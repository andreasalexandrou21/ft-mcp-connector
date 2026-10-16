# Financial Times MCP connector

Reads FT's public RSS feeds (headlines, links, publish dates, short summaries).
No login, no API key, nothing paywalled is bypassed.

## Why RSS and not "the FT API"

FT has no public developer API. The API that exists is licensed to syndication
partners (the OpenAI/FT content deal is that kind of arrangement) and isn't
something you can sign up for as an individual. RSS is the only thing FT
actually publishes for open consumption, so that's what this wraps.

This means: headlines, links and teaser text, not full article bodies. Most
linked articles are behind FT's paywall. If you need the full text of a
specific article you already have access to, open the link yourself (or
point a logged-in browser tool at it); this connector won't fetch it for you.

## Setup

```bash
cd ft-mcp
python3 -m venv .venv
source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

Add to your Claude Desktop / Claude Code MCP config (`claude_desktop_config.json`
or the equivalent `.mcp.json`):

```json
{
  "mcpServers": {
    "financial-times": {
      "command": "/full/path/to/ft-mcp/.venv/bin/python",
      "args": ["/full/path/to/ft-mcp/server.py"]
    }
  }
}
```

On Windows, point `command` at `.venv\Scripts\python.exe`.

Restart Claude Desktop (or reload the MCP servers in Claude Code) after editing
the config.

## Tools exposed

- `list_sections()`: section names and feed URLs (26 sections: home, markets,
  companies, world, opinion, work-careers, and per-industry/per-region feeds).
- `get_headlines(section="home", limit=15)`: recent items for one section.
- `search_headlines(query, sections=None, limit=20)`: keyword search across
  headline + summary text in one or more sections.

All 26 feed URLs were fetched and confirmed live (HTTP 200, real entries) as
of 2026-10-16. FT can change these without notice; if one starts 404ing,
remove it from the `SECTIONS` dict in `server.py`.
