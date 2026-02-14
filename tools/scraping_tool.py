"""
Custom Firecrawl-based scraping tool for VoC data collection.
Used by the Scraper agent to fetch OneMain Financial feedback from public URLs.
"""

import os
from typing import Type

from pydantic import BaseModel, Field

try:
    from crewai.tools import BaseTool
except ImportError:
    from langchain_core.tools import BaseTool  # type: ignore


class ScrapingToolInput(BaseModel):
    """Input schema for ScrapingTool."""

    url: str = Field(
        ...,
        description="Full URL to scrape (e.g. Trustpilot, Google Reviews, or Reddit page).",
    )
    include_html: bool = Field(
        default=False,
        description="If True, include raw HTML in the result; otherwise return markdown only.",
    )


class ScrapingTool(BaseTool):
    """
    Fetches web page content for OneMain Financial VoC sources using Firecrawl.
    Converts pages to markdown for downstream analysis by the Analyst and Reporter agents.
    """

    name: str = "firecrawl_scraper"
    description: str = (
        "Scrapes a given URL and returns the page content as markdown (and optionally HTML). "
        "Use this to fetch customer reviews or discussions from Trustpilot, Google Reviews, Reddit, etc. "
        "Requires FIRECRAWL_API_KEY to be set."
    )
    args_schema: Type[BaseModel] = ScrapingToolInput

    def _run(self, url: str, include_html: bool = False) -> str:
        """Scrape the URL and return markdown (and optionally HTML) content."""
        api_key = os.environ.get("FIRECRAWL_API_KEY")
        if not api_key:
            return (
                "Error: FIRECRAWL_API_KEY environment variable is not set. "
                "Set it to your Firecrawl API key from https://firecrawl.dev"
            )

        try:
            from firecrawl import Firecrawl
        except ImportError as e:
            return f"Error: firecrawl-py is not installed. Install with: pip install firecrawl-py. {e!s}"

        formats = ["markdown"]
        if include_html:
            formats.append("html")

        try:
            client = Firecrawl(api_key=api_key)
            result = client.scrape(url, formats=formats)
        except Exception as e:
            return f"Scraping failed for {url}: {e!s}"

        if not result:
            return f"No content returned for {url}."

        # Handle dict response: { "markdown": "...", "html": "..." } or nested under "data"
        if isinstance(result, dict):
            data = result.get("data", result)
            markdown = data.get("markdown", "") if isinstance(data, dict) else ""
            html_block = ""
            if include_html and isinstance(data, dict) and data.get("html"):
                html_block = f"\n\n--- Raw HTML (excerpt) ---\n{data.get('html', '')[:5000]}"
            if not markdown and isinstance(result, dict) and result.get("markdown"):
                markdown = result["markdown"]
            return (markdown or "No markdown content extracted.") + html_block

        # If SDK returns an object with attributes
        if hasattr(result, "markdown"):
            return getattr(result, "markdown", "") or "No markdown content extracted."
        return str(result)
