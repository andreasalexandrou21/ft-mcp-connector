"""
Financial Times MCP connector.

Scope and limits (read this before relying on it):

- The FT does not offer a public content API for individual developers.
  Its developer API is licensed to syndication partners only (the kind
  of deal OpenAI and Big Data struck with FT), not something you can
  sign up for.
- This connector instead reads FT's own public RSS feeds. That is
  legitimate: FT publishes these feeds itself for syndication/readers.
- RSS only gives you headline, URL, publish date and a short standfirst
  (teaser), never full article text. Most FT articles are paywalled
  past that; this tool will not and cannot get around that. If you want
  full text, you need your own FT subscription and would have to open
  the link yourself (or in a browser automation tool that is logged in
  as you) rather than through this connector.
- All 26 section feed URLs below were fetched and parsed successfully
  as of 2026-10-16 (each returned HTTP 200 with real entries).
"""

from __future__ import annotations

import httpx
import feedparser
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("financial-times")

# name -> feed url (all verified live, see module docstring)
SECTIONS: dict[str, str] = {
    "home": "https://www.ft.com/rss/home",
    "markets": "https://www.ft.com/markets?format=rss",
    "global-economy": "https://www.ft.com/global-economy?format=rss",
    "emerging-markets": "https://www.ft.com/emerging-markets?format=rss",
    "opinion": "https://www.ft.com/opinion?format=rss",
    "world": "https://www.ft.com/world?format=rss",
    "companies": "https://www.ft.com/companies?format=rss",
    "energy": "https://www.ft.com/energy?format=rss",
    "climate-capital": "https://www.ft.com/climate-capital?format=rss",
    "work-careers": "https://www.ft.com/work-careers?format=rss",
    "china": "https://www.ft.com/china?format=rss",
    "africa": "https://www.ft.com/africa?format=rss",
    "uk": "https://www.ft.com/world/uk?format=rss",
    "us": "https://www.ft.com/world/us?format=rss",
    "financials": "https://www.ft.com/companies/financials?format=rss",
    "technology": "https://www.ft.com/companies/technology?format=rss",
    "health": "https://www.ft.com/companies/health?format=rss",
    "industrials": "https://www.ft.com/companies/industrials?format=rss",
    "media": "https://www.ft.com/companies/media?format=rss",
    "professional-services": "https://www.ft.com/companies/professional-services?format=rss",
    "retail-consumer": "https://www.ft.com/companies/retail-consumer?format=rss",
    "telecoms": "https://www.ft.com/companies/telecoms?format=rss",
    "europe": "https://www.ft.com/world/europe?format=rss",
    "americas": "https://www.ft.com/world/americas?format=rss",
    "asia-pacific": "https://www.ft.com/world/asia-pacific?format=rss",
    "mideast": "https://www.ft.com/world/mideast?format=rss",
}

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; personal-ft-rss-reader/1.0)"}


def _fetch_feed(url: str):
    with httpx.Client(timeout=10.0, headers=_HEADERS, follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return feedparser.parse(resp.content)


@mcp.tool()
def list_sections() -> dict:
    """List the FT RSS sections this connector knows about and their feed URLs."""
    return dict(SECTIONS)


@mcp.tool()
def get_headlines(section: str = "home", limit: int = 15) -> list[dict]:
    """Get recent FT headlines for a section (see list_sections for valid names).

    Returns title, link, published date and a short summary/standfirst for each
    item. Does NOT return full article text (FT paywalls that)."""
    if section not in SECTIONS:
        raise ValueError(
            f"Unknown section '{section}'. Call list_sections() for valid names."
        )
    feed = _fetch_feed(SECTIONS[section])
    items = []
    for entry in feed.entries[:limit]:
        items.append(
            {
                "title": entry.get("title"),
                "link": entry.get("link"),
                "published": entry.get("published", entry.get("updated")),
                "summary": entry.get("summary"),
            }
        )
    return items


@mcp.tool()
def search_headlines(query: str, sections: list[str] | None = None, limit: int = 20) -> list[dict]:
    """Search recent FT headlines/summaries across one or more sections for a
    keyword (case-insensitive substring match over title + summary).

    If `sections` is omitted, searches across home, markets, companies,
    global-economy and world. Does NOT search full article text, only what
    the RSS feed exposes."""
    target_sections = sections or ["home", "markets", "companies", "global-economy", "world"]
    query_lower = query.lower()
    results = []
    for section in target_sections:
        if section not in SECTIONS:
            continue
        feed = _fetch_feed(SECTIONS[section])
        for entry in feed.entries:
            title = entry.get("title", "") or ""
            summary = entry.get("summary", "") or ""
            if query_lower in title.lower() or query_lower in summary.lower():
                results.append(
                    {
                        "section": section,
                        "title": title,
                        "link": entry.get("link"),
                        "published": entry.get("published", entry.get("updated")),
                        "summary": summary,
                    }
                )
            if len(results) >= limit:
                return results
    return results


if __name__ == "__main__":
    import os

    # Local stdio use (Claude Desktop config pointing straight at this file):
    #   python server.py
    # Remote HTTP use (deployed, added as a custom connector by URL):
    #   python server.py --http
    # Railway (or any host setting $PORT) runs this via the Dockerfile, which
    # always uses --http.
    if "--http" in __import__("sys").argv or os.environ.get("MCP_TRANSPORT") == "http":
        port = int(os.environ.get("PORT", "8000"))
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
    else:
        mcp.run()
